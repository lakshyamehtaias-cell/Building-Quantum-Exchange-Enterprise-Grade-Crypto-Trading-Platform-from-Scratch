import React, { useState } from 'react';
import { View, Text, TouchableOpacity, ScrollView, StyleSheet, Modal, ActivityIndicator, Alert } from 'react-native';
import { useGame } from '../game/GameContext';
import { MONETIZATION_CONFIG, MonetizationService } from '../services/MonetizationService';

export const ShopScreen: React.FC = () => {
  const { state, buyGemsPack, claimRewardedAd } = useGame();
  const [loadingProduct, setLoadingProduct] = useState<string | null>(null);
  const [purchaseNotice, setPurchaseNotice] = useState<string | null>(null);

  const handlePurchaseGems = async (productId: string, gemsAmount: number) => {
    setLoadingProduct(productId);
    await MonetizationService.requestInAppPurchase(
      productId,
      (pId, priceUSD) => {
        setLoadingProduct(null);
        buyGemsPack(gemsAmount, priceUSD);
        setPurchaseNotice(`Purchased ${gemsAmount} Quantum Gems for $${priceUSD}!`);
      },
      (error) => {
        setLoadingProduct(null);
        Alert.alert('Purchase Cancelled', error);
      }
    );
  };

  const handleWatchAdGems = async () => {
    setLoadingProduct('ad_gems');
    await MonetizationService.showRewardedAd(
      () => {
        setLoadingProduct(null);
        claimRewardedAd('instant_gems');
        setPurchaseNotice('Watch Rewarded Ad: Earned +30 Gems!');
      },
      (error) => {
        setLoadingProduct(null);
        Alert.alert('Ad Error', error);
      }
    );
  };

  return (
    <ScrollView style={styles.container}>
      {/* Header & Current Gems */}
      <View style={styles.headerBox}>
        <Text style={styles.headerTitle}>QUANTUM STORE & MONETIZATION HUB</Text>
        <Text style={styles.gemBalance}>💎 Balance: {state.gems} Gems</Text>
        <Text style={styles.subtext}>Total Purchases: ${state.stats.usdSpent.toFixed(2)} USD</Text>
      </View>

      {/* Free Gems via Rewarded Ads */}
      <View style={styles.sectionBox}>
        <Text style={styles.sectionTitle}>🎬 FREE GEM REWARD ADS</Text>
        <View style={styles.freeAdCard}>
          <View style={{ flex: 1 }}>
            <Text style={styles.cardTitle}>Watch Video Ad</Text>
            <Text style={styles.cardDesc}>Watch 15-sec video to instantly earn 30 Quantum Gems.</Text>
          </View>
          <TouchableOpacity style={styles.watchBtn} onPress={handleWatchAdGems}>
            <Text style={styles.watchBtnText}>CLAIM +30 💎</Text>
          </TouchableOpacity>
        </View>
      </View>

      {/* In-App Purchase Gem Packs */}
      <View style={styles.sectionBox}>
        <Text style={styles.sectionTitle}>💳 IN-APP PURCHASE GEM VAULT</Text>
        {MONETIZATION_CONFIG.iapProducts.map((product) => (
          <View key={product.productId} style={styles.iapCard}>
            <Text style={styles.gemIcon}>💎</Text>
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.cardTitle}>{product.title}</Text>
              <Text style={styles.cardDesc}>{product.description}</Text>
              <Text style={styles.gemBadge}>+{product.gemsAmount} Gems</Text>
            </View>

            <TouchableOpacity
              style={styles.buyBtn}
              onPress={() => handlePurchaseGems(product.productId, product.gemsAmount)}
            >
              <Text style={styles.buyBtnText}>${product.priceUSD}</Text>
            </TouchableOpacity>
          </View>
        ))}
      </View>

      {/* Developer Revenue & Payout Notice */}
      <View style={styles.trustBadge}>
        <Text style={styles.trustTitle}>🔒 Secure Developer Billing</Text>
        <Text style={styles.trustText}>
          In-App Purchases processed securely via Apple App Store / Google Play / RevenueCat. Ads monetized via Google AdMob & Unity Ads.
        </Text>
      </View>

      {/* Processing Modal */}
      <Modal visible={!!loadingProduct} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalBox}>
            <ActivityIndicator size="large" color="#00F0FF" />
            <Text style={styles.modalText}>Processing Transaction...</Text>
            <Text style={styles.modalSubText}>Connecting to App Store / Play Billing API</Text>
          </View>
        </View>
      </Modal>

      {/* Purchase Success Modal */}
      <Modal visible={!!purchaseNotice} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalBox}>
            <Text style={{ fontSize: 40, marginBottom: 10 }}>🎉</Text>
            <Text style={styles.modalTitle}>Success!</Text>
            <Text style={styles.modalText}>{purchaseNotice}</Text>
            <TouchableOpacity style={styles.closeBtn} onPress={() => setPurchaseNotice(null)}>
              <Text style={styles.closeBtnText}>DONE</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  headerBox: { backgroundColor: '#161B22', padding: 16, borderRadius: 12, marginBottom: 16, borderWidth: 1, borderColor: '#30363D' },
  headerTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold' },
  gemBalance: { color: '#00F0FF', fontSize: 22, fontWeight: 'bold', marginTop: 4 },
  subtext: { color: '#8B949E', fontSize: 11, marginTop: 4 },
  sectionBox: { marginBottom: 16 },
  sectionTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold', marginBottom: 10 },
  freeAdCard: {
    backgroundColor: '#161B22',
    padding: 14,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#00F0FF',
  },
  cardTitle: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 14 },
  cardDesc: { color: '#8B949E', fontSize: 11, marginTop: 2 },
  watchBtn: { backgroundColor: '#00F0FF', paddingHorizontal: 12, paddingVertical: 8, borderRadius: 8 },
  watchBtnText: { color: '#0B0E14', fontWeight: 'bold', fontSize: 12 },
  iapCard: {
    backgroundColor: '#161B22',
    padding: 14,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 10,
    borderWidth: 1,
    borderColor: '#30363D',
  },
  gemIcon: { fontSize: 32 },
  gemBadge: { color: '#FFB800', fontSize: 12, fontWeight: 'bold', marginTop: 4 },
  buyBtn: { backgroundColor: '#238636', paddingHorizontal: 16, paddingVertical: 10, borderRadius: 8, minWidth: 70, alignItems: 'center' },
  buyBtnText: { color: '#FFF', fontWeight: 'bold', fontSize: 13 },
  trustBadge: { backgroundColor: '#161B22', padding: 12, borderRadius: 10, marginBottom: 30, borderWidth: 1, borderColor: '#21262D' },
  trustTitle: { color: '#00FF66', fontSize: 12, fontWeight: 'bold' },
  trustText: { color: '#8B949E', fontSize: 10, marginTop: 4 },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.85)', justifyContent: 'center', alignItems: 'center' },
  modalBox: { backgroundColor: '#161B22', padding: 24, borderRadius: 16, width: '80%', alignItems: 'center', borderWidth: 1, borderColor: '#30363D' },
  modalTitle: { color: '#FFFFFF', fontSize: 18, fontWeight: 'bold', marginBottom: 8 },
  modalText: { color: '#00F0FF', fontSize: 14, textAlign: 'center', marginBottom: 8 },
  modalSubText: { color: '#8B949E', fontSize: 11 },
  closeBtn: { backgroundColor: '#238636', paddingHorizontal: 20, paddingVertical: 10, borderRadius: 8, marginTop: 16 },
  closeBtnText: { color: '#FFF', fontWeight: 'bold' },
});
