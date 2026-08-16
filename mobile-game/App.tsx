import React, { useState } from 'react';
import { SafeAreaView, View, Text, TouchableOpacity, StyleSheet, Modal, StatusBar } from 'react-native';
import { GameProvider, useGame } from './src/game/GameContext';
import { MiningScreen } from './src/screens/MiningScreen';
import { UpgradesScreen } from './src/screens/UpgradesScreen';
import { MarketScreen } from './src/screens/MarketScreen';
import { ShopScreen } from './src/screens/ShopScreen';
import { SeasonPassScreen } from './src/screens/SeasonPassScreen';
import { PrestigeScreen } from './src/screens/PrestigeScreen';
import { MonetizationGuideScreen } from './src/screens/MonetizationGuideScreen';

type Tab = 'mining' | 'upgrades' | 'market' | 'shop' | 'pass' | 'prestige' | 'guide';

const MainAppContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState<Tab>('mining');
  const { offlineEarnings, clearOfflineEarningsNotice } = useGame();

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor="#0B0E14" />

      {/* Main Content View */}
      <View style={styles.screenContainer}>
        {activeTab === 'mining' && <MiningScreen />}
        {activeTab === 'upgrades' && <UpgradesScreen />}
        {activeTab === 'market' && <MarketScreen />}
        {activeTab === 'shop' && <ShopScreen />}
        {activeTab === 'pass' && <SeasonPassScreen />}
        {activeTab === 'prestige' && <PrestigeScreen />}
        {activeTab === 'guide' && <MonetizationGuideScreen />}
      </View>

      {/* Offline Earnings Welcome Back Modal */}
      <Modal visible={!!offlineEarnings} transparent animationType="slide">
        <View style={styles.modalOverlay}>
          <View style={styles.modalBox}>
            <Text style={{ fontSize: 44 }}>💤 ➔ ⚡</Text>
            <Text style={styles.modalTitle}>Welcome Back, Miner!</Text>
            <Text style={styles.modalSubText}>
              Your Rigs & Bots mined while you were away ({Math.floor((offlineEarnings?.elapsedSeconds || 0) / 60)} mins)
            </Text>
            <Text style={styles.offlineEarningsVal}>
              +${Math.floor(offlineEarnings?.earnings || 0).toLocaleString()} Quantum Cash
            </Text>
            <TouchableOpacity style={styles.claimOfflineBtn} onPress={clearOfflineEarningsNotice}>
              <Text style={styles.claimOfflineBtnText}>COLLECT EARNINGS</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>

      {/* Navigation Tab Bar */}
      <View style={styles.navBar}>
        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('mining')}>
          <Text style={[styles.navIcon, activeTab === 'mining' && styles.activeIcon]}>⛏️</Text>
          <Text style={[styles.navLabel, activeTab === 'mining' && styles.activeLabel]}>Mine</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('upgrades')}>
          <Text style={[styles.navIcon, activeTab === 'upgrades' && styles.activeIcon]}>💻</Text>
          <Text style={[styles.navLabel, activeTab === 'upgrades' && styles.activeLabel]}>Rigs</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('market')}>
          <Text style={[styles.navIcon, activeTab === 'market' && styles.activeIcon]}>📈</Text>
          <Text style={[styles.navLabel, activeTab === 'market' && styles.activeLabel]}>Market</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('shop')}>
          <Text style={[styles.navIcon, activeTab === 'shop' && styles.activeIcon]}>💎</Text>
          <Text style={[styles.navLabel, activeTab === 'shop' && styles.activeLabel]}>Shop</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('pass')}>
          <Text style={[styles.navIcon, activeTab === 'pass' && styles.activeIcon]}>🎫</Text>
          <Text style={[styles.navLabel, activeTab === 'pass' && styles.activeLabel]}>Pass</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('prestige')}>
          <Text style={[styles.navIcon, activeTab === 'prestige' && styles.activeIcon]}>⚛️</Text>
          <Text style={[styles.navLabel, activeTab === 'prestige' && styles.activeLabel]}>Rebirth</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.navItem} onPress={() => setActiveTab('guide')}>
          <Text style={[styles.navIcon, activeTab === 'guide' && styles.activeIcon]}>💰</Text>
          <Text style={[styles.navLabel, activeTab === 'guide' && styles.activeLabel]}>Payouts</Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
};

export default function App() {
  return (
    <GameProvider>
      <MainAppContent />
    </GameProvider>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14' },
  screenContainer: { flex: 1 },
  navBar: {
    flexDirection: 'row',
    backgroundColor: '#161B22',
    borderTopWidth: 1,
    borderTopColor: '#30363D',
    paddingVertical: 8,
    justifyContent: 'space-around',
  },
  navItem: { alignItems: 'center', flex: 1 },
  navIcon: { fontSize: 18, opacity: 0.6 },
  activeIcon: { opacity: 1, transform: [{ scale: 1.15 }] },
  navLabel: { color: '#8B949E', fontSize: 10, marginTop: 2 },
  activeLabel: { color: '#00F0FF', fontWeight: 'bold' },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.85)', justifyContent: 'center', alignItems: 'center' },
  modalBox: { backgroundColor: '#161B22', padding: 24, borderRadius: 16, width: '85%', alignItems: 'center', borderWidth: 1, borderColor: '#238636' },
  modalTitle: { color: '#FFFFFF', fontSize: 18, fontWeight: 'bold', marginVertical: 8 },
  modalSubText: { color: '#8B949E', fontSize: 12, textAlign: 'center' },
  offlineEarningsVal: { color: '#00FF66', fontSize: 20, fontWeight: 'bold', marginVertical: 12 },
  claimOfflineBtn: { backgroundColor: '#238636', paddingHorizontal: 24, paddingVertical: 12, borderRadius: 8 },
  claimOfflineBtnText: { color: '#FFF', fontWeight: 'bold', fontSize: 12 },
});
