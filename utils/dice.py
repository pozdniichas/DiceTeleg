from config import MULTIPLIERS, STREAK_TARGET, STREAK_REQUIRED, STREAK_MULTIPLIER

def calculate_payout(amount: float, result: int, current_streak: int) -> tuple[float, float, int]:
    """
    Calculate payout and next streak state based on dice roll result.
    Returns: (payout_amount, multiplier, new_streak)
    """
    base_multiplier = MULTIPLIERS.get(result, 0.0)
    new_streak = 0
    multiplier = base_multiplier
    
    if result == STREAK_TARGET:
        new_streak = current_streak + 1
        if new_streak == STREAK_REQUIRED:
            multiplier = STREAK_MULTIPLIER
            new_streak = 0 # reset streak after hitting the jackpot
            
    payout = amount * multiplier
    return payout, multiplier, new_streak
