import React from 'react';
import { View, Text, TouchableOpacity, FlatList, StyleSheet } from 'react-native';
import { useGame } from '../game/GameContext';

export const MarketScreen: React.FC = () => {
  const { state, buyCoin, sellCoin } = useGame();

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>QUANTUM CRYPTO EXCHANGE</Text>
        <Text style={styles.cashBalance}>⚡ Balance: ${Math.floor(state.quantumCash).toLocaleString()}</Text>
      </View>

      <FlatList
        data={state.marketRates}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => {
          const owned = state.marketPortfolio[item.id] || 0;
          const isPositive = item.priceChangePercent >= 0;

          return (
            <View style={styles.coinCard}>
              <View style={styles.coinTop}>
                <View style={styles.coinIdentity}>
                  <Text style={[styles.badge, { backgroundColor: item.color }]}>{item.symbol}</Text>
                  <View style={{ marginLeft: 10 }}>
                    <Text style={styles.coinName}>{item.name}</Text>
                    <Text style={styles.coinOwned}>Owned: {owned} coins</Text>
                  </View>
                </View>

                <View style={{ alignItems: 'flex-end' }}>
                  <Text style={styles.coinPrice}>${item.currentPrice}</Text>
                  <Text style={[styles.changeText, { color: isPositive ? '#00FF66' : '#FF4D4D' }]}>
                    {isPositive ? '▲ +' : '▼ '}{item.priceChangePercent}%
                  </Text>
                </View>
              </View>

              {/* Trade Action Buttons */}
              <View style={styles.tradeRow}>
                <TouchableOpacity style={styles.buyBtn} onPress={() => buyCoin(item.id, 1)}>
                  <Text style={styles.btnText}>BUY 1 (${item.currentPrice})</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  disabled={owned < 1}
                  style={[styles.sellBtn, owned < 1 && styles.disabledBtn]}
                  onPress={() => sellCoin(item.id, 1)}
                >
                  <Text style={styles.btnText}>SELL 1</Text>
                </TouchableOpacity>
              </View>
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
  coinCard: { backgroundColor: '#161B22', borderRadius: 12, padding: 14, marginBottom: 12, borderWidth: 1, borderColor: '#30363D' },
  coinTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  coinIdentity: { flexDirection: 'row', alignItems: 'center' },
  badge: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 6, color: '#FFF', fontWeight: 'bold', fontSize: 12 },
  coinName: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 14 },
  coinOwned: { color: '#8B949E', fontSize: 11, marginTop: 2 },
  coinPrice: { color: '#FFFFFF', fontSize: 16, fontWeight: 'bold' },
  changeText: { fontSize: 11, fontWeight: 'bold', marginTop: 2 },
  tradeRow: { flexDirection: 'row', justifyContent: 'space-between' },
  buyBtn: { backgroundColor: '#1F6FEB', borderRadius: 8, paddingVertical: 8, flex: 0.48, alignItems: 'center' },
  sellBtn: { backgroundColor: '#238636', borderRadius: 8, paddingVertical: 8, flex: 0.48, alignItems: 'center' },
  disabledBtn: { backgroundColor: '#21262D', opacity: 0.5 },
  btnText: { color: '#FFF', fontWeight: 'bold', fontSize: 12 },
});
