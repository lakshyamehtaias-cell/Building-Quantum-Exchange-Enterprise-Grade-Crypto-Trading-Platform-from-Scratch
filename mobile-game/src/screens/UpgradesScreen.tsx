import React from 'react';
import { View, Text, TouchableOpacity, FlatList, StyleSheet } from 'react-native';
import { useGame } from '../game/GameContext';
import { INITIAL_UPGRADES } from '../game/constants';
import { getUpgradeCost } from '../game/engine';

export const UpgradesScreen: React.FC = () => {
  const { state, buyUpgrade } = useGame();

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>MINING RIG & HARDWARE UPGRADES</Text>
        <Text style={styles.cashBalance}>⚡ Cash: ${Math.floor(state.quantumCash).toLocaleString()}</Text>
      </View>

      <FlatList
        data={INITIAL_UPGRADES}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => {
          const currentLevel = state.upgrades[item.id] || 0;
          const cost = getUpgradeCost(item.id, currentLevel);
          const canAfford = state.quantumCash >= cost;

          return (
            <View style={styles.card}>
              <Text style={styles.icon}>{item.icon}</Text>
              <View style={styles.info}>
                <Text style={styles.name}>{item.name}</Text>
                <Text style={styles.desc}>{item.description}</Text>
                <View style={styles.statsRow}>
                  <Text style={styles.levelText}>Lvl {currentLevel}</Text>
                  <Text style={styles.bonusText}>
                    +{item.baseDPS * (currentLevel + 1)} H/s | +{item.baseClickPower * (currentLevel + 1)} Click
                  </Text>
                </View>
              </View>

              <TouchableOpacity
                disabled={!canAfford}
                style={[styles.buyBtn, !canAfford && styles.disabledBtn]}
                onPress={() => buyUpgrade(item.id)}
              >
                <Text style={styles.buyBtnText}>UPGRADE</Text>
                <Text style={styles.costText}>${cost.toLocaleString()}</Text>
              </TouchableOpacity>
            </View>
          );
        }}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  header: { marginBottom: 12, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  headerTitle: { color: '#8B949E', fontSize: 12, fontWeight: 'bold' },
  cashBalance: { color: '#238636', fontSize: 14, fontWeight: 'bold' },
  card: {
    backgroundColor: '#161B22',
    borderRadius: 12,
    padding: 12,
    marginBottom: 10,
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#30363D',
  },
  icon: { fontSize: 32, marginRight: 12 },
  info: { flex: 1, marginRight: 8 },
  name: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 14 },
  desc: { color: '#8B949E', fontSize: 11, marginVertical: 2 },
  statsRow: { flexDirection: 'row', marginTop: 4 },
  levelText: { color: '#00F0FF', fontSize: 11, fontWeight: 'bold', marginRight: 8 },
  bonusText: { color: '#00FF66', fontSize: 11 },
  buyBtn: { backgroundColor: '#238636', borderRadius: 8, paddingHorizontal: 12, paddingVertical: 8, alignItems: 'center', minWidth: 80 },
  disabledBtn: { backgroundColor: '#21262D', opacity: 0.5 },
  buyBtnText: { color: '#FFF', fontWeight: 'bold', fontSize: 11 },
  costText: { color: '#FFB800', fontSize: 10, fontWeight: 'bold', marginTop: 2 },
});
