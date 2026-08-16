import { INITIAL_UPGRADES } from './constants';
import { PlayerState } from './types';

export function getUpgradeCost(upgradeId: string, currentLevel: number): number {
  const config = INITIAL_UPGRADES.find((u) => u.id === upgradeId);
  if (!config) return 0;
  return Math.floor(config.baseCost * Math.pow(config.costMultiplier, currentLevel));
}

export function calculateDPS(state: PlayerState): number {
  let baseDPS = 0;
  for (const upgrade of INITIAL_UPGRADES) {
    const level = state.upgrades[upgrade.id] || 0;
    baseDPS += upgrade.baseDPS * level;
  }

  // Active Ad Boost (2x) check
  const isBoostActive = state.activeBoostTimer > Date.now();
  const boostMult = isBoostActive ? 2 : 1;

  // Rebirth multiplier
  const totalMult = state.rebirthMultiplier * boostMult;

  return baseDPS * totalMult;
}

export function calculateClickPower(state: PlayerState): number {
  let basePower = 1;
  for (const upgrade of INITIAL_UPGRADES) {
    const level = state.upgrades[upgrade.id] || 0;
    basePower += upgrade.baseClickPower * level;
  }

  const isBoostActive = state.activeBoostTimer > Date.now();
  const boostMult = isBoostActive ? 2 : 1;

  return basePower * state.rebirthMultiplier * boostMult;
}

export function calculateOfflineEarnings(state: PlayerState, nowTimestamp: number): { elapsedSeconds: number; earnings: number } {
  const lastSaved = state.lastSavedTimestamp || nowTimestamp;
  const elapsedSeconds = Math.max(0, Math.floor((nowTimestamp - lastSaved) / 1000));

  if (elapsedSeconds <= 5) {
    return { elapsedSeconds: 0, earnings: 0 };
  }

  // Cap max offline duration to 12 hours (43200 seconds)
  const effectiveSeconds = Math.min(elapsedSeconds, 43200);
  const dps = calculateDPS(state);

  // 80% efficiency for offline earnings by default
  const earnings = Math.floor(dps * effectiveSeconds * 0.8);
  return { elapsedSeconds: effectiveSeconds, earnings };
}

export function calculateRebirthGains(state: PlayerState): { newMultiplier: number; minRequiredToRebirth: number; canRebirth: boolean } {
  const minRequired = 100000;
  if (state.totalMinedLifetime < minRequired) {
    return { newMultiplier: state.rebirthMultiplier, minRequiredToRebirth: minRequired, canRebirth: false };
  }

  // Formula: multiplier gain based on total mined lifetime
  const extraMult = Math.floor(Math.sqrt(state.totalMinedLifetime / minRequired) * 10) / 10;
  const newMultiplier = state.rebirthMultiplier + extraMult;

  return { newMultiplier, minRequiredToRebirth: minRequired, canRebirth: true };
}

export function updateMarketPrices(state: PlayerState): PlayerState {
  const updatedCoins = state.marketRates.map((coin) => {
    // Random fluctuation between -5% and +6%
    const changePct = (Math.random() * 11 - 5) / 100;
    let newPrice = coin.currentPrice * (1 + changePct);

    // Keep within reasonable bounds relative to base price (0.3x to 3x)
    newPrice = Math.max(coin.basePrice * 0.3, Math.min(coin.basePrice * 3, newPrice));
    newPrice = Math.round(newPrice * 100) / 100;

    const newHistory = [...coin.priceHistory.slice(1), newPrice];

    return {
      ...coin,
      currentPrice: newPrice,
      priceChangePercent: Math.round(changePct * 1000) / 10,
      priceHistory: newHistory,
    };
  });

  return {
    ...state,
    marketRates: updatedCoins,
  };
}
