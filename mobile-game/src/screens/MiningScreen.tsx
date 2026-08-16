import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet, Modal, ActivityIndicator } from 'react-native';
import { useGame } from '../game/GameContext';
import { MonetizationService } from '../services/MonetizationService';

export const MiningScreen: React.FC = () => {
  const { state, dps, clickPower, handleTap, claimRewardedAd } = useGame();
  const [tapParticles, setTapParticles] = useState<{ id: number; x: number; y: number }[]>([]);
  const [adLoading, setAdLoading] = useState(false);
  const [adSuccessModal, setAdSuccessModal] = useState<string | null>(null);

  const isBoostActive = state.activeBoostTimer > Date.now();
  const remainingBoostMs = Math.max(0, state.activeBoostTimer - Date.now());
  const remainingBoostMins = Math.floor(remainingBoostMs / (1000 * 60));

  const onTapCoin = (event: any) => {
    handleTap();

    // Create tap visual pop effect
    const { locationX, locationY } = event.nativeEvent;
    const newId = Date.now() + Math.random();
    setTapParticles((prev) => [...prev.slice(-10), { id: newId, x: locationX || 120, y: locationY || 120 }]);

    setTimeout(() => {
      setTapParticles((prev) => prev.filter((p) => p.id !== newId));
    }, 600);
  };

  const handleWatchAd = async (type: 'double_boost' | 'instant_gems' | 'cash_boost') => {
    setAdLoading(true);
    await MonetizationService.showRewardedAd(
      () => {
        setAdLoading(false);
        claimRewardedAd(type);
        if (type === 'double_boost') setAdSuccessModal('4 Hours of 2x Hashing Speed Activated!');
        if (type === 'instant_gems') setAdSuccessModal('+30 Free Gems Credited!');
        if (type === 'cash_boost') setAdSuccessModal('Instant Quantum Cash Injection Credited!');
      },
      (err) => {
        setAdLoading(false);
        alert(err);
      }
    );
  };

  return (
    <View style={styles.container}>
      {/* Top Bar Stats */}
      <View style={styles.statsHeader}>
        <View style={styles.statBox}>
          <Text style={styles.statLabel}>QUANTUM CASH</Text>
          <Text style={styles.statValue}>⚡ ${Math.floor(state.quantumCash).toLocaleString()}</Text>
        </View>
        <View style={styles.statBox}>
          <Text style={styles.statLabel}>GEMS</Text>
          <Text style={[styles.statValue, { color: '#00F0FF' }]}>💎 {state.gems}</Text>
        </View>
      </View>

      <View style={styles.rateCard}>
        <Text style={styles.rateText}>Mining Speed: <Text style={styles.highlight}>{Math.round(dps).toLocaleString()} H/s</Text></Text>
        <Text style={styles.rateText}>Tap Yield: <Text style={styles.highlight}>+${Math.round(clickPower)} / Tap</Text></Text>
        {isBoostActive && (
          <View style={styles.boostBadge}>
            <Text style={styles.boostText}>🔥 2X BOOST ACTIVE ({remainingBoostMins}m remaining)</Text>
          </View>
        )}
      </View>

      {/* Tap Mining Centerpiece */}
      <View style={styles.miningArea}>
        <TouchableOpacity activeOpacity={0.8} style={styles.coinButton} onPress={onTapCoin}>
          <Text style={styles.coinIcon}>⚛️</Text>
          <Text style={styles.tapText}>TAP TO CRUNCH BLOCK</Text>
        </TouchableOpacity>

        {tapParticles.map((p) => (
          <Text key={p.id} style={[styles.particleText, { left: p.x, top: p.y }]}>
            +${Math.round(clickPower)}
          </Text>
        ))}
      </View>

      {/* Quick Monetization Action Buttons */}
      <View style={styles.adActionContainer}>
        <Text style={styles.adSectionTitle}>🎬 WATCH REWARDED AD FOR BOOSTS</Text>
        <View style={styles.adRow}>
          <TouchableOpacity style={styles.adBtn} onPress={() => handleWatchAd('double_boost')}>
            <Text style={styles.adBtnTitle}>⚡ 2X BOOST</Text>
            <Text style={styles.adBtnSub}>4 Hours Speed</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.adBtn} onPress={() => handleWatchAd('instant_gems')}>
            <Text style={styles.adBtnTitle}>💎 30 GEMS</Text>
            <Text style={styles.adBtnSub}>Free Instant</Text>
          </TouchableOpacity>
        </View>
      </View>

      {/* Ad Loading Overlay */}
      <Modal visible={adLoading} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalBox}>
            <ActivityIndicator size="large" color="#00F0FF" />
            <Text style={styles.modalText}>Loading Rewarded Video Ad...</Text>
            <Text style={styles.modalSubText}>Simulating Google AdMob Network Stream</Text>
          </View>
        </View>
      </Modal>

      {/* Ad Success Modal */}
      <Modal visible={!!adSuccessModal} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalBox}>
            <Text style={{ fontSize: 40, marginBottom: 10 }}>🎉</Text>
            <Text style={styles.modalTitle}>Reward Granted!</Text>
            <Text style={styles.modalText}>{adSuccessModal}</Text>
            <TouchableOpacity style={styles.closeBtn} onPress={() => setAdSuccessModal(null)}>
              <Text style={styles.closeBtnText}>CLAIM & CONTINUE</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  statsHeader: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 12 },
  statBox: { backgroundColor: '#161B22', padding: 12, borderRadius: 10, width: '48%', borderLeftWidth: 3, borderLeftColor: '#00F0FF' },
  statLabel: { color: '#8B949E', fontSize: 10, fontWeight: 'bold' },
  statValue: { color: '#238636', fontSize: 18, fontWeight: 'bold', marginTop: 4 },
  rateCard: { backgroundColor: '#161B22', padding: 12, borderRadius: 10, marginBottom: 16 },
  rateText: { color: '#E6EDE3', fontSize: 13, marginBottom: 2 },
  highlight: { color: '#00F0FF', fontWeight: 'bold' },
  boostBadge: { backgroundColor: '#388BFD33', padding: 6, borderRadius: 6, marginTop: 6, borderLeftWidth: 3, borderLeftColor: '#388BFD' },
  boostText: { color: '#58A6FF', fontSize: 12, fontWeight: 'bold' },
  miningArea: { flex: 1, justifyContent: 'center', alignItems: 'center', position: 'relative' },
  coinButton: {
    width: 200,
    height: 200,
    borderRadius: 100,
    backgroundColor: '#1F2937',
    borderWidth: 4,
    borderColor: '#00F0FF',
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 10,
    shadowColor: '#00F0FF',
    shadowRadius: 15,
    shadowOpacity: 0.5,
  },
  coinIcon: { fontSize: 72 },
  tapText: { color: '#00F0FF', fontSize: 11, fontWeight: 'bold', marginTop: 8 },
  particleText: { position: 'absolute', color: '#00FF66', fontSize: 18, fontWeight: 'bold' },
  adActionContainer: { marginTop: 10 },
  adSectionTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold', marginBottom: 8, textAlign: 'center' },
  adRow: { flexDirection: 'row', justifyContent: 'space-between' },
  adBtn: { backgroundColor: '#21262D', padding: 12, borderRadius: 10, width: '48%', alignItems: 'center', borderWidth: 1, borderColor: '#30363D' },
  adBtnTitle: { color: '#FFB800', fontWeight: 'bold', fontSize: 14 },
  adBtnSub: { color: '#8B949E', fontSize: 11, marginTop: 2 },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.85)', justifyContent: 'center', alignItems: 'center' },
  modalBox: { backgroundColor: '#161B22', padding: 24, borderRadius: 16, width: '80%', alignItems: 'center', borderWidth: 1, borderColor: '#30363D' },
  modalTitle: { color: '#FFFFFF', fontSize: 18, fontWeight: 'bold', marginBottom: 8 },
  modalText: { color: '#00F0FF', fontSize: 14, textAlign: 'center', marginBottom: 8 },
  modalSubText: { color: '#8B949E', fontSize: 11 },
  closeBtn: { backgroundColor: '#238636', paddingHorizontal: 20, paddingVertical: 10, borderRadius: 8, marginTop: 16 },
  closeBtnText: { color: '#FFF', fontWeight: 'bold' },
});
