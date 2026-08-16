import React from 'react';
import { View, Text, TouchableOpacity, ScrollView, StyleSheet } from 'react-native';
import { useGame } from '../game/GameContext';
import { SEASON_PASS_REWARDS } from '../game/constants';

export const SeasonPassScreen: React.FC = () => {
  const { state, claimSeasonReward, unlockPremiumSeasonPass } = useGame();

  const currentLevel = state.seasonPass.level;
  const currentXP = state.seasonPass.xp;
  const isPremiumUnlocked = state.seasonPass.isPremiumUnlocked;

  return (
    <ScrollView style={styles.container}>
      <View style={styles.headerBox}>
        <Text style={styles.headerTitle}>QUANTUM BATTLE PASS - SEASON 1</Text>
        <Text style={styles.levelText}>Level {currentLevel} ({currentXP} XP)</Text>

        {!isPremiumUnlocked ? (
          <TouchableOpacity style={styles.unlockBtn} onPress={unlockPremiumSeasonPass}>
            <Text style={styles.unlockBtnText}>UNLOCK PREMIUM PASS (200 💎)</Text>
          </TouchableOpacity>
        ) : (
          <View style={styles.unlockedBadge}>
            <Text style={styles.unlockedText}>★ PREMIUM PASS ACTIVATED ★</Text>
          </View>
        )}
      </View>

      <Text style={styles.sectionTitle}>SEASON TIER REWARDS</Text>

      {SEASON_PASS_REWARDS.map((tier) => {
        const isReached = currentLevel >= tier.level;
        const isFreeClaimed = state.seasonPass.claimedFree.includes(tier.level);
        const isPremClaimed = state.seasonPass.claimedPremium.includes(tier.level);

        return (
          <View key={tier.level} style={[styles.tierCard, !isReached && styles.lockedCard]}>
            <View style={styles.tierHeader}>
              <Text style={styles.tierLevelText}>TIER {tier.level}</Text>
              <Text style={styles.xpText}>{tier.requiredXP} XP</Text>
            </View>

            <View style={styles.rewardsRow}>
              {/* Free Tier Reward */}
              <View style={styles.rewardCol}>
                <Text style={styles.rewardType}>FREE</Text>
                <Text style={styles.rewardLabel}>{tier.freeReward.label}</Text>
                <TouchableOpacity
                  disabled={!isReached || isFreeClaimed}
                  style={[styles.claimBtn, (!isReached || isFreeClaimed) && styles.disabledClaim]}
                  onPress={() => claimSeasonReward(tier.level, false)}
                >
                  <Text style={styles.claimBtnText}>{isFreeClaimed ? 'CLAIMED' : 'CLAIM'}</Text>
                </TouchableOpacity>
              </View>

              {/* Premium Tier Reward */}
              <View style={[styles.rewardCol, styles.premiumCol]}>
                <Text style={[styles.rewardType, { color: '#FFB800' }]}>PREMIUM ★</Text>
                <Text style={styles.rewardLabel}>{tier.premiumReward.label}</Text>
                <TouchableOpacity
                  disabled={!isReached || !isPremiumUnlocked || isPremClaimed}
                  style={[styles.claimBtn, styles.premClaimBtn, (!isReached || !isPremiumUnlocked || isPremClaimed) && styles.disabledClaim]}
                  onPress={() => claimSeasonReward(tier.level, true)}
                >
                  <Text style={styles.claimBtnText}>{isPremClaimed ? 'CLAIMED' : 'CLAIM'}</Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>
        );
      })}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  headerBox: { backgroundColor: '#161B22', padding: 16, borderRadius: 12, marginBottom: 16, borderWidth: 1, borderColor: '#30363D' },
  headerTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold' },
  levelText: { color: '#00F0FF', fontSize: 20, fontWeight: 'bold', marginTop: 4 },
  unlockBtn: { backgroundColor: '#FFB800', padding: 12, borderRadius: 8, marginTop: 10, alignItems: 'center' },
  unlockBtnText: { color: '#0B0E14', fontWeight: 'bold', fontSize: 12 },
  unlockedBadge: { backgroundColor: '#FFB80022', padding: 8, borderRadius: 6, marginTop: 10, borderWidth: 1, borderColor: '#FFB800' },
  unlockedText: { color: '#FFB800', fontWeight: 'bold', textAlign: 'center', fontSize: 11 },
  sectionTitle: { color: '#8B949E', fontSize: 11, fontWeight: 'bold', marginBottom: 10 },
  tierCard: { backgroundColor: '#161B22', borderRadius: 12, padding: 14, marginBottom: 12, borderWidth: 1, borderColor: '#30363D' },
  lockedCard: { opacity: 0.6 },
  tierHeader: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 8 },
  tierLevelText: { color: '#FFFFFF', fontWeight: 'bold', fontSize: 14 },
  xpText: { color: '#8B949E', fontSize: 11 },
  rewardsRow: { flexDirection: 'row', justifyContent: 'space-between' },
  rewardCol: { backgroundColor: '#0B0E14', padding: 10, borderRadius: 8, flex: 0.48, alignItems: 'center' },
  premiumCol: { borderColor: '#FFB80044', borderWidth: 1 },
  rewardType: { color: '#00F0FF', fontSize: 10, fontWeight: 'bold', marginBottom: 4 },
  rewardLabel: { color: '#FFF', fontSize: 12, fontWeight: 'bold', marginBottom: 8, textAlign: 'center' },
  claimBtn: { backgroundColor: '#238636', paddingHorizontal: 12, paddingVertical: 6, borderRadius: 6, width: '100%', alignItems: 'center' },
  premClaimBtn: { backgroundColor: '#D29922' },
  disabledClaim: { backgroundColor: '#21262D', opacity: 0.5 },
  claimBtnText: { color: '#FFF', fontWeight: 'bold', fontSize: 11 },
});
