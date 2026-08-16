import React from 'react';
import { View, Text, TouchableOpacity, ScrollView, StyleSheet } from 'react-native';
import { useGame } from '../game/GameContext';
import { calculateRebirthGains } from '../game/engine';

export const PrestigeScreen: React.FC = () => {
  const { state, performRebirth } = useGame();
  const gains = calculateRebirthGains(state);

  return (
    <ScrollView style={styles.container}>
      <View style={styles.headerBox}>
        <Text style={styles.headerTitle}>QUANTUM REBIRTH & MULTIPLIER PRESTIGE</Text>
        <Text style={styles.multiplierText}>Current Multiplier: {state.rebirthMultiplier.toFixed(1)}x</Text>
        <Text style={styles.rebirthCount}>Total Rebirths Completed: {state.totalRebirths}</Text>
      </View>

      <View style={styles.infoBox}>
        <Text style={styles.infoTitle}>⚛️ What is Quantum Rebirth?</Text>
        <Text style={styles.infoText}>
          Initiating a Quantum Rebirth resets your Quantum Cash balance and Rig Upgrades in exchange for a PERMANENT multiplier to ALL future mining speeds and tap yields.
        </Text>
      </View>

      <View style={styles.gainCard}>
        <Text style={styles.gainTitle}>REBIRTH ESTIMATE</Text>
        <Text style={styles.statLine}>
          Lifetime Mined: <Text style={styles.highlight}>${Math.floor(state.totalMinedLifetime).toLocaleString()}</Text>
        </Text>
        <Text style={styles.statLine}>
          Required To Rebirth: <Text style={styles.highlight}>${gains.minRequiredToRebirth.toLocaleString()}</Text>
        </Text>

        <View style={styles.newMultBox}>
          <Text style={styles.newMultLabel}>New Multiplier After Rebirth:</Text>
          <Text style={styles.newMultVal}>{gains.newMultiplier.toFixed(1)}x</Text>
        </View>

        <TouchableOpacity
          disabled={!gains.canRebirth}
          style={[styles.rebirthBtn, !gains.canRebirth && styles.disabledBtn]}
          onPress={() => {
            if (performRebirth()) {
              alert('Quantum Rebirth Complete! Permanent Multiplier Boosted!');
            }
          }}
        >
          <Text style={styles.rebirthBtnText}>
            {gains.canRebirth ? 'INITIATE QUANTUM REBIRTH' : 'NEED MORE LIFETIME CASH'}
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  headerBox: { backgroundColor: '#161B22', padding: 16, borderRadius: 12, marginBottom: 16, borderWidth: 1, borderColor: '#A020F0' },
  headerTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold' },
  multiplierText: { color: '#A020F0', fontSize: 22, fontWeight: 'bold', marginTop: 4 },
  rebirthCount: { color: '#8B949E', fontSize: 11, marginTop: 4 },
  infoBox: { backgroundColor: '#161B22', padding: 14, borderRadius: 12, marginBottom: 16, borderWidth: 1, borderColor: '#30363D' },
  infoTitle: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 13, marginBottom: 6 },
  infoText: { color: '#8B949E', fontSize: 11, lineHeight: 16 },
  gainCard: { backgroundColor: '#161B22', padding: 16, borderRadius: 12, borderWidth: 1, borderColor: '#30363D', alignItems: 'center' },
  gainTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold', marginBottom: 10 },
  statLine: { color: '#FFF', fontSize: 12, marginBottom: 4 },
  highlight: { color: '#00F0FF', fontWeight: 'bold' },
  newMultBox: { backgroundColor: '#0B0E14', padding: 14, borderRadius: 10, marginVertical: 14, width: '100%', alignItems: 'center' },
  newMultLabel: { color: '#8B949E', fontSize: 11 },
  newMultVal: { color: '#00FF66', fontSize: 28, fontWeight: 'bold', marginTop: 4 },
  rebirthBtn: { backgroundColor: '#A020F0', paddingVertical: 12, paddingHorizontal: 20, borderRadius: 8, width: '100%', alignItems: 'center' },
  disabledBtn: { backgroundColor: '#21262D', opacity: 0.5 },
  rebirthBtnText: { color: '#FFF', fontWeight: 'bold', fontSize: 12 },
});
