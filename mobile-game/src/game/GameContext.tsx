import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { PlayerState, CryptoCoin } from './types';
import { INITIAL_UPGRADES, INITIAL_MARKET_COINS } from './constants';
import {
  calculateDPS,
  calculateClickPower,
  getUpgradeCost,
  calculateOfflineEarnings,
  calculateRebirthGains,
  updateMarketPrices,
} from './engine';

const STORAGE_KEY = '@blockminer_game_state_v1';

const DEFAULT_STATE: PlayerState = {
  quantumCash: 100,
  gems: 20,
  totalMinedLifetime: 100,
  totalRebirths: 0,
  rebirthMultiplier: 1.0,
  upgrades: {},
  marketPortfolio: { qtc: 0, btq: 0, ethq: 0, solq: 0 },
  marketRates: INITIAL_MARKET_COINS,
  seasonPass: {
    level: 1,
    xp: 0,
    claimedFree: [],
    claimedPremium: [],
    isPremiumUnlocked: false,
  },
  activeBoostTimer: 0,
  stats: {
    totalTaps: 0,
    adsWatched: 0,
    gemsPurchased: 0,
    usdSpent: 0,
    tradeVolume: 0,
  },
  dailyReward: {
    streak: 0,
    lastClaimTimestamp: 0,
  },
  lastSavedTimestamp: Date.now(),
};

interface GameContextType {
  state: PlayerState;
  dps: number;
  clickPower: number;
  offlineEarnings: { elapsedSeconds: number; earnings: number } | null;
  clearOfflineEarningsNotice: () => void;
  handleTap: () => void;
  buyUpgrade: (upgradeId: string) => boolean;
  buyGemsPack: (gemsAmount: number, usdPrice: number) => void;
  claimRewardedAd: (rewardType: 'double_boost' | 'instant_gems' | 'cash_boost') => void;
  performRebirth: () => boolean;
  buyCoin: (coinId: string, amount: number) => boolean;
  sellCoin: (coinId: string, amount: number) => boolean;
  claimSeasonReward: (level: number, isPremium: boolean) => boolean;
  unlockPremiumSeasonPass: () => boolean;
  claimDailyReward: () => boolean;
  resetGame: () => void;
}

const GameContext = createContext<GameContextType | undefined>(undefined);

export const GameProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, setState] = useState<PlayerState>(DEFAULT_STATE);
  const [isLoaded, setIsLoaded] = useState(false);
  const [offlineNotice, setOfflineNotice] = useState<{ elapsedSeconds: number; earnings: number } | null>(null);

  // 1. Load saved state on mount
  useEffect(() => {
    const loadSavedState = async () => {
      try {
        const json = await AsyncStorage.getItem(STORAGE_KEY);
        if (json) {
          const parsed: PlayerState = JSON.parse(json);
          const now = Date.now();
          const offlineRes = calculateOfflineEarnings(parsed, now);

          if (offlineRes.earnings > 0) {
            parsed.quantumCash += offlineRes.earnings;
            parsed.totalMinedLifetime += offlineRes.earnings;
            setOfflineNotice(offlineRes);
          }
          parsed.lastSavedTimestamp = now;
          setState(parsed);
        }
      } catch (err) {
        console.error('Failed to load state', err);
      } finally {
        setIsLoaded(true);
      }
    };
    loadSavedState();
  }, []);

  // 2. Save state periodically
  useEffect(() => {
    if (!isLoaded) return;
    const saveState = async () => {
      try {
        const toSave = { ...state, lastSavedTimestamp: Date.now() };
        await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(toSave));
      } catch (err) {
        console.error('Failed to save state', err);
      }
    };
    const saveInterval = setInterval(saveState, 5000);
    return () => clearInterval(saveInterval);
  }, [state, isLoaded]);

  // 3. Game tick loop (1 second) for DPS and market price fluctuations
  useEffect(() => {
    if (!isLoaded) return;
    const tickInterval = setInterval(() => {
      setState((prev) => {
        const currentDPS = calculateDPS(prev);
        const newCash = prev.quantumCash + currentDPS;
        const newLifetime = prev.totalMinedLifetime + currentDPS;

        // Add XP to Season Pass passively
        const newXP = prev.seasonPass.xp + 1;
        let newLevel = prev.seasonPass.level;
        if (newXP >= newLevel * 150 && newLevel < 5) {
          newLevel += 1;
        }

        // Randomly tick market prices (20% chance per second)
        let updatedState: PlayerState = {
          ...prev,
          quantumCash: newCash,
          totalMinedLifetime: newLifetime,
          seasonPass: {
            ...prev.seasonPass,
            xp: newXP,
            level: newLevel,
          },
        };

        if (Math.random() < 0.2) {
          updatedState = updateMarketPrices(updatedState);
        }

        return updatedState;
      });
    }, 1000);

    return () => clearInterval(tickInterval);
  }, [isLoaded]);

  const dps = calculateDPS(state);
  const clickPower = calculateClickPower(state);

  const clearOfflineEarningsNotice = () => setOfflineNotice(null);

  const handleTap = () => {
    const power = calculateClickPower(state);
    setState((prev) => ({
      ...prev,
      quantumCash: prev.quantumCash + power,
      totalMinedLifetime: prev.totalMinedLifetime + power,
      stats: {
        ...prev.stats,
        totalTaps: prev.stats.totalTaps + 1,
      },
    }));
  };

  const buyUpgrade = (upgradeId: string): boolean => {
    const currentLevel = state.upgrades[upgradeId] || 0;
    const cost = getUpgradeCost(upgradeId, currentLevel);

    if (state.quantumCash < cost) return false;

    setState((prev) => ({
      ...prev,
      quantumCash: prev.quantumCash - cost,
      upgrades: {
        ...prev.upgrades,
        [upgradeId]: currentLevel + 1,
      },
    }));
    return true;
  };

  const buyGemsPack = (gemsAmount: number, usdPrice: number) => {
    setState((prev) => ({
      ...prev,
      gems: prev.gems + gemsAmount,
      stats: {
        ...prev.stats,
        gemsPurchased: prev.stats.gemsPurchased + gemsAmount,
        usdSpent: Math.round((prev.stats.usdSpent + usdPrice) * 100) / 100,
      },
    }));
  };

  const claimRewardedAd = (rewardType: 'double_boost' | 'instant_gems' | 'cash_boost') => {
    const now = Date.now();
    setState((prev) => {
      let newBoost = prev.activeBoostTimer;
      let newGems = prev.gems;
      let newCash = prev.quantumCash;

      if (rewardType === 'double_boost') {
        const currentRemaining = Math.max(0, prev.activeBoostTimer - now);
        newBoost = now + currentRemaining + 4 * 60 * 60 * 1000; // +4 hours
      } else if (rewardType === 'instant_gems') {
        newGems += 30;
      } else if (rewardType === 'cash_boost') {
        const instantCash = Math.max(500, calculateDPS(prev) * 600); // 10 mins of DPS
        newCash += instantCash;
      }

      return {
        ...prev,
        activeBoostTimer: newBoost,
        gems: newGems,
        quantumCash: newCash,
        stats: {
          ...prev.stats,
          adsWatched: prev.stats.adsWatched + 1,
        },
      };
    });
  };

  const performRebirth = (): boolean => {
    const gains = calculateRebirthGains(state);
    if (!gains.canRebirth) return false;

    setState((prev) => ({
      ...prev,
      quantumCash: 0,
      upgrades: {},
      totalRebirths: prev.totalRebirths + 1,
      rebirthMultiplier: gains.newMultiplier,
    }));
    return true;
  };

  const buyCoin = (coinId: string, amount: number): boolean => {
    const coin = state.marketRates.find((c) => c.id === coinId);
    if (!coin) return false;

    const totalCost = coin.currentPrice * amount;
    if (state.quantumCash < totalCost) return false;

    setState((prev) => {
      const currentOwned = prev.marketPortfolio[coinId] || 0;
      return {
        ...prev,
        quantumCash: prev.quantumCash - totalCost,
        marketPortfolio: {
          ...prev.marketPortfolio,
          [coinId]: currentOwned + amount,
        },
        stats: {
          ...prev.stats,
          tradeVolume: prev.stats.tradeVolume + totalCost,
        },
      };
    });
    return true;
  };

  const sellCoin = (coinId: string, amount: number): boolean => {
    const coin = state.marketRates.find((c) => c.id === coinId);
    if (!coin) return false;

    const currentOwned = state.marketPortfolio[coinId] || 0;
    if (currentOwned < amount) return false;

    const totalValue = coin.currentPrice * amount;

    setState((prev) => ({
      ...prev,
      quantumCash: prev.quantumCash + totalValue,
      marketPortfolio: {
        ...prev.marketPortfolio,
        [coinId]: currentOwned - amount,
      },
      stats: {
        ...prev.stats,
        tradeVolume: prev.stats.tradeVolume + totalValue,
      },
    }));
    return true;
  };

  const claimSeasonReward = (level: number, isPremium: boolean): boolean => {
    if (state.seasonPass.level < level) return false;

    if (isPremium) {
      if (!state.seasonPass.isPremiumUnlocked) return false;
      if (state.seasonPass.claimedPremium.includes(level)) return false;
    } else {
      if (state.seasonPass.claimedFree.includes(level)) return false;
    }

    setState((prev) => {
      const updatedFree = isPremium ? prev.seasonPass.claimedFree : [...prev.seasonPass.claimedFree, level];
      const updatedPrem = isPremium ? [...prev.seasonPass.claimedPremium, level] : prev.seasonPass.claimedPremium;

      let gemsToAdd = 0;
      let cashToAdd = 0;

      if (!isPremium) {
        if (level === 1) cashToAdd = 500;
        if (level === 2) gemsToAdd = 10;
        if (level === 3) cashToAdd = 2500;
        if (level === 4) gemsToAdd = 25;
      } else {
        if (level === 1) gemsToAdd = 50;
        if (level === 2) cashToAdd = 10000;
        if (level === 4) gemsToAdd = 250;
      }

      return {
        ...prev,
        gems: prev.gems + gemsToAdd,
        quantumCash: prev.quantumCash + cashToAdd,
        seasonPass: {
          ...prev.seasonPass,
          claimedFree: updatedFree,
          claimedPremium: updatedPrem,
        },
      };
    });
    return true;
  };

  const unlockPremiumSeasonPass = (): boolean => {
    const gemCost = 200;
    if (state.gems < gemCost || state.seasonPass.isPremiumUnlocked) return false;

    setState((prev) => ({
      ...prev,
      gems: prev.gems - gemCost,
      seasonPass: {
        ...prev.seasonPass,
        isPremiumUnlocked: true,
      },
    }));
    return true;
  };

  const claimDailyReward = (): boolean => {
    const now = Date.now();
    const oneDayMs = 24 * 60 * 60 * 1000;
    if (now - state.dailyReward.lastClaimTimestamp < oneDayMs) return false;

    const newStreak = (state.dailyReward.streak % 7) + 1;
    const rewardGems = newStreak * 15;

    setState((prev) => ({
      ...prev,
      gems: prev.gems + rewardGems,
      dailyReward: {
        streak: newStreak,
        lastClaimTimestamp: now,
      },
    }));
    return true;
  };

  const resetGame = () => {
    AsyncStorage.removeItem(STORAGE_KEY);
    setState(DEFAULT_STATE);
  };

  return (
    <GameContext.Provider
      value={{
        state,
        dps,
        clickPower,
        offlineEarnings: offlineNotice,
        clearOfflineEarningsNotice,
        handleTap,
        buyUpgrade,
        buyGemsPack,
        claimRewardedAd,
        performRebirth,
        buyCoin,
        sellCoin,
        claimSeasonReward,
        unlockPremiumSeasonPass,
        claimDailyReward,
        resetGame,
      }}
    >
      {children}
    </GameContext.Provider>
  );
};

export const useGame = () => {
  const ctx = useContext(GameContext);
  if (!ctx) throw new Error('useGame must be used within a GameProvider');
  return ctx;
};
