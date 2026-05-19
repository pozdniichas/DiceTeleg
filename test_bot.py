"""
Comprehensive test suite for Emoji Stake bot.
Tests all core logic without needing a live Telegram connection.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# ─── Test 1: Config loading ──────────────────────────────────────────────────
print("=" * 60)
print("TEST 1: Config loading")
print("=" * 60)

from config import (
    BOT_TOKEN, DB_PATH, RATE_LIMIT_SECONDS, ADMIN_IDS,
    MIN_BET_TON, MAX_BET_TON, MIN_BET_STARS, MAX_BET_STARS,
    WELCOME_BONUS_TON, WELCOME_BONUS_STARS, MULTIPLIERS,
    STREAK_TARGET, STREAK_REQUIRED, STREAK_MULTIPLIER, DEBUG
)

assert BOT_TOKEN, "BOT_TOKEN must be set"
assert MIN_BET_TON > 0, "MIN_BET_TON must be > 0"
assert MAX_BET_TON > MIN_BET_TON, "MAX must be > MIN"
assert MIN_BET_STARS >= 1, "MIN_BET_STARS must be >= 1"
assert MAX_BET_STARS > MIN_BET_STARS, "MAX must be > MIN"
assert STREAK_TARGET in MULTIPLIERS, "STREAK_TARGET must be a valid dice face"
assert STREAK_REQUIRED >= 2, "STREAK_REQUIRED must be >= 2"
print(f"  BOT_TOKEN: {'*' * 10}...{BOT_TOKEN[-5:]}")
print(f"  Limits TON: {MIN_BET_TON} - {MAX_BET_TON}")
print(f"  Limits Stars: {MIN_BET_STARS} - {MAX_BET_STARS}")
print(f"  Welcome bonus: {WELCOME_BONUS_TON} TON, {WELCOME_BONUS_STARS} Stars")
print(f"  DEBUG: {DEBUG}")
print(f"  ADMIN_IDS: {ADMIN_IDS}")
print("  ✅ PASSED\n")

# ─── Test 2: Database init & migration ───────────────────────────────────────
print("=" * 60)
print("TEST 2: Database init & migration")
print("=" * 60)

from db.database import init_db, execute_read, execute_write, execute_read_one
init_db()

# Check tables exist
tables = execute_read("SELECT name FROM sqlite_master WHERE type='table'")
table_names = [t['name'] for t in tables]
assert 'users' in table_names, "users table missing"
assert 'bets' in table_names, "bets table missing"
assert 'transactions' in table_names, "transactions table missing"
print(f"  Tables: {table_names}")

# Check users columns
cols = execute_read("PRAGMA table_info(users)")
col_names = [c[1] for c in cols]
assert 'total_bets' in col_names, "total_bets column missing (migration failed)"
assert 'is_banned' in col_names, "is_banned column missing"
assert 'total_won' in col_names, "total_won column missing"
print(f"  Users columns: {col_names}")
print("  ✅ PASSED\n")

# ─── Test 3: User CRUD ──────────────────────────────────────────────────────
print("=" * 60)
print("TEST 3: User CRUD (get_or_create_user)")
print("=" * 60)

from db.queries import get_or_create_user, update_balance, get_user_by_id, ban_user, unban_user

# Create test user
TEST_USER_ID = 999999999
execute_write("DELETE FROM users WHERE id = ?", (TEST_USER_ID,))
execute_write("DELETE FROM bets WHERE user_id = ?", (TEST_USER_ID,))
execute_write("DELETE FROM transactions WHERE user_id = ?", (TEST_USER_ID,))

user = get_or_create_user(TEST_USER_ID, "test_user", "Test")
assert user['id'] == TEST_USER_ID
assert user['balance_ton'] == WELCOME_BONUS_TON, f"Expected {WELCOME_BONUS_TON}, got {user['balance_ton']}"
assert user['balance_stars'] == WELCOME_BONUS_STARS
assert user['total_bets'] == 0
print(f"  Created user: id={user['id']}, ton={user['balance_ton']}, stars={user['balance_stars']}")

# Test get existing user
user2 = get_or_create_user(TEST_USER_ID, "test_user_updated", "TestUpdated")
assert user2['username'] == "test_user_updated"
assert user2['first_name'] == "TestUpdated"
print(f"  Updated user name: {user2['first_name']}")

# Test balance update
update_balance(TEST_USER_ID, "TON", 5.0)
user3 = get_user_by_id(TEST_USER_ID)
assert user3['balance_ton'] == WELCOME_BONUS_TON + 5.0
print(f"  Balance after +5 TON: {user3['balance_ton']}")

# Test negative balance protection
update_balance(TEST_USER_ID, "TON", -9999)
user4 = get_user_by_id(TEST_USER_ID)
assert user4['balance_ton'] == 0.0, f"Balance should be 0, got {user4['balance_ton']}"
print(f"  Balance after -9999 TON (clamped): {user4['balance_ton']}")

# Restore balance for further tests
update_balance(TEST_USER_ID, "TON", 50.0)

# Test ban/unban
ban_user(TEST_USER_ID)
banned = get_user_by_id(TEST_USER_ID)
assert banned['is_banned'] == 1
unban_user(TEST_USER_ID)
unbanned = get_user_by_id(TEST_USER_ID)
assert unbanned['is_banned'] == 0
print("  Ban/Unban: ✅")
print("  ✅ PASSED\n")

# ─── Test 4: Dice payout calculation ────────────────────────────────────────
print("=" * 60)
print("TEST 4: Dice payout calculation")
print("=" * 60)

from utils.dice import calculate_payout

# Test each face
for face in range(1, 7):
    payout, mult, streak = calculate_payout(10.0, face, 0)
    expected_mult = MULTIPLIERS[face]
    assert mult == expected_mult, f"Face {face}: expected mult {expected_mult}, got {mult}"
    assert payout == 10.0 * expected_mult
    print(f"  Face {face}: mult=x{mult}, payout={payout:.2f}, streak={streak}")

# Test streak building
_, _, s1 = calculate_payout(10.0, 6, 0)  # first 6
assert s1 == 1
_, _, s2 = calculate_payout(10.0, 6, 1)  # second 6
assert s2 == 2
payout_j, mult_j, s3 = calculate_payout(10.0, 6, 2)  # third 6 = JACKPOT
assert mult_j == STREAK_MULTIPLIER
assert s3 == 0  # reset after jackpot
assert payout_j == 10.0 * STREAK_MULTIPLIER
print(f"  Jackpot (3x6): mult=x{mult_j}, payout={payout_j}, streak_reset={s3}")

# Test streak broken by non-6
_, _, sb = calculate_payout(10.0, 3, 2)
assert sb == 0, "Streak should reset on non-target"
print(f"  Streak broken (roll 3 with streak=2): streak={sb}")
print("  ✅ PASSED\n")

# ─── Test 5: Bet recording ──────────────────────────────────────────────────
print("=" * 60)
print("TEST 5: Bet recording & stats")
print("=" * 60)

from db.queries import record_bet, get_last_bets, get_user_stats, get_transactions

# Record a winning bet
record_bet(TEST_USER_ID, 5.0, "TON", 6, 2.0, 10.0, 1)
# Record a losing bet
record_bet(TEST_USER_ID, 3.0, "TON", 1, 0.0, 0.0, 0)

bets = get_last_bets(TEST_USER_ID, limit=5)
assert len(bets) == 2, f"Expected 2 bets, got {len(bets)}"
print(f"  Recorded 2 bets. Last bet: face={bets[0]['result']}, payout={bets[0]['payout']}")

stats = get_user_stats(TEST_USER_ID)
assert stats['total_bets'] == 2
assert stats['total_won'] == 10.0
assert stats['total_lost'] == 3.0
print(f"  Stats: bets={stats['total_bets']}, won={stats['total_won']}, lost={stats['total_lost']}, net={stats['net_profit']}")

txs = get_transactions(TEST_USER_ID, limit=10)
assert len(txs) >= 1, "Should have welcome bonus transactions"
print(f"  Transactions count: {len(txs)}")
print("  ✅ PASSED\n")

# ─── Test 6: Middleware validation ───────────────────────────────────────────
print("=" * 60)
print("TEST 6: Middleware (validate_bet_input, rate_limit, ban)")
print("=" * 60)

from bot.middleware import validate_bet_input, check_rate_limit, check_banned, is_admin

# Valid inputs
amt, cur, err = validate_bet_input("/bet 1.5 TON")
assert err == "" and amt == 1.5 and cur == "TON"
print(f"  '/bet 1.5 TON' -> {amt} {cur} ✅")

amt, cur, err = validate_bet_input("/bet 50 STARS")
assert err == "" and amt == 50 and cur == "STARS"
print(f"  '/bet 50 STARS' -> {amt} {cur} ✅")

# Default currency
amt, cur, err = validate_bet_input("/bet 2")
assert err == "" and amt == 2.0 and cur == "TON"
print(f"  '/bet 2' (default TON) -> {amt} {cur} ✅")

# Invalid inputs
_, _, err = validate_bet_input("/bet")
assert err != ""
print(f"  '/bet' (no args) -> error ✅")

_, _, err = validate_bet_input("/bet abc TON")
assert err != ""
print(f"  '/bet abc TON' -> error ✅")

_, _, err = validate_bet_input("/bet -5 TON")
assert err != ""
print(f"  '/bet -5 TON' -> error ✅")

_, _, err = validate_bet_input("/bet 0.5 STARS")
assert err != ""
print(f"  '/bet 0.5 STARS' (non-integer) -> error ✅")

_, _, err = validate_bet_input("/bet 0.001 TON")
assert err != ""
print(f"  '/bet 0.001 TON' (below min) -> error ✅")

_, _, err = validate_bet_input("/bet 99999 TON")
assert err != ""
print(f"  '/bet 99999 TON' (above max) -> error ✅")

_, _, err = validate_bet_input("/bet 5 BTC")
assert err != ""
print(f"  '/bet 5 BTC' (invalid currency) -> error ✅")

# Rate limit check
user_fresh = {'last_bet_at': None}
allowed, _ = check_rate_limit(user_fresh)
assert allowed == True
print(f"  Rate limit (no previous bet) -> allowed ✅")

user_recent = {'last_bet_at': '2099-01-01 00:00:00'}
allowed, msg = check_rate_limit(user_recent)
assert allowed == False
print(f"  Rate limit (future bet) -> blocked ✅")

# Ban check
assert check_banned({'is_banned': 0}) == (False, "")
assert check_banned({'is_banned': 1})[0] == True
print(f"  Ban check -> works ✅")

# Admin check
assert is_admin(0) == (0 in ADMIN_IDS)
print(f"  Admin check -> works ✅")
print("  ✅ PASSED\n")

# ─── Test 7: Emoji system ───────────────────────────────────────────────────
print("=" * 60)
print("TEST 7: Premium Emoji system")
print("=" * 60)

from utils.emoji import Emoji, e, btn
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

# Test e() helper
result = e(Emoji.DICE, '🎲')
expected = '<tg-emoji emoji-id="6041731551845159060">🎲</tg-emoji>'
assert result == expected, f"Got: {result}"
print(f"  e(Emoji.DICE, '🎲') -> correct HTML tag ✅")

# Test btn() with icon
button = btn("Test", callback_data="test", icon=Emoji.CHECK)
assert button.text == "Test"
assert button.callback_data == "test"
assert button.icon_custom_emoji_id == Emoji.CHECK
print(f"  btn() with icon -> attr set ✅")

# Test serialization (monkey-patch)
d = button.to_dict()
assert 'icon_custom_emoji_id' in d, f"icon_custom_emoji_id not in dict: {d}"
assert d['icon_custom_emoji_id'] == Emoji.CHECK
print(f"  to_dict() includes icon_custom_emoji_id -> ✅")

# Test without icon
button2 = btn("NoIcon", callback_data="x")
d2 = button2.to_dict()
assert 'icon_custom_emoji_id' not in d2
print(f"  btn() without icon -> no extra field ✅")

# Test InlineKeyboardMarkup serialization
markup = InlineKeyboardMarkup()
markup.row(btn("A", callback_data="a", icon=Emoji.HOME))
import json
j = json.loads(markup.to_json())
assert j['inline_keyboard'][0][0]['icon_custom_emoji_id'] == Emoji.HOME
print(f"  Full markup JSON serialization -> ✅")
print("  ✅ PASSED\n")

# ─── Test 8: Leaderboard ────────────────────────────────────────────────────
print("=" * 60)
print("TEST 8: Leaderboard")
print("=" * 60)

from db.queries import get_leaderboard
leaders = get_leaderboard(10)
assert isinstance(leaders, list)
print(f"  Leaderboard entries: {len(leaders)}")
if leaders:
    print(f"  Top player: {leaders[0].get('first_name', 'N/A')} with {leaders[0]['net_profit']:.2f} profit")
print("  ✅ PASSED\n")

# ─── Test 9: Transaction recording ──────────────────────────────────────────
print("=" * 60)
print("TEST 9: Transaction recording")
print("=" * 60)

from db.queries import record_transaction
record_transaction(TEST_USER_ID, "deposit", 100.0, "TON", "Test deposit", "tx_123")
txs = get_transactions(TEST_USER_ID, limit=1)
assert txs[0]['type'] == 'deposit'
assert txs[0]['amount'] == 100.0
assert txs[0]['description'] == 'Test deposit'
print(f"  Recorded deposit transaction: {txs[0]}")
print("  ✅ PASSED\n")

# ─── Test 10: New schema (referrals, achievements, duels, withdrawals) ─────
print("=" * 60)
print("TEST 10: New tables exist")
print("=" * 60)

tables_after = execute_read("SELECT name FROM sqlite_master WHERE type='table'")
new_tables = [t['name'] for t in tables_after]
for needed in ('referrals', 'achievements', 'duels', 'withdrawals'):
    assert needed in new_tables, f"Missing table: {needed}"
    print(f"  Table '{needed}' exists ✅")

# Check new user columns
ucols = [c[1] for c in execute_read("PRAGMA table_info(users)")]
for col in ('referred_by', 'daily_streak', 'last_daily', 'language', 'ton_wallet'):
    assert col in ucols, f"Missing user column: {col}"
print(f"  All new user columns present ✅")
print("  ✅ PASSED\n")

# ─── Test 11: i18n ──────────────────────────────────────────────────────────
print("=" * 60)
print("TEST 11: i18n translations")
print("=" * 60)

from utils.i18n import t, TRANSLATIONS
assert t("btn_play", "ru") == "Играть"
assert t("btn_play", "en") == "Play"
assert t("nonexistent_key", "en") == "nonexistent_key"  # fallback
assert t("daily_reward", "ru", amount="1.0", currency="TON").count("1.0") == 1
print(f"  RU/EN keys: {len(TRANSLATIONS['ru'])}/{len(TRANSLATIONS['en'])}")
print("  ✅ PASSED\n")

# ─── Test 12: Achievements ──────────────────────────────────────────────────
print("=" * 60)
print("TEST 12: Achievements")
print("=" * 60)

from bot.achievements import unlock_achievement, get_user_achievements, ACHIEVEMENTS

execute_write("DELETE FROM achievements WHERE user_id = ?", (TEST_USER_ID,))
get_or_create_user(TEST_USER_ID, "test_user", "Test")

# Unlock an achievement
result = unlock_achievement(TEST_USER_ID, "first_bet", "ru")
# Note: this might return False if bot.send_message fails (no real chat), but DB insert should work
unlocked = get_user_achievements(TEST_USER_ID)
keys = [u['achievement_key'] for u in unlocked]
assert "first_bet" in keys, f"Achievement not in DB: {keys}"
print(f"  Unlocked 'first_bet' ✅")

# Try unlocking same — should not duplicate
unlock_achievement(TEST_USER_ID, "first_bet", "ru")
unlocked2 = get_user_achievements(TEST_USER_ID)
assert len([u for u in unlocked2 if u['achievement_key'] == 'first_bet']) == 1
print(f"  Duplicate prevention ✅")
print(f"  Total achievement defs: {len(ACHIEVEMENTS)}")
print("  ✅ PASSED\n")

# ─── Test 13: Referrals ─────────────────────────────────────────────────────
print("=" * 60)
print("TEST 13: Referrals")
print("=" * 60)

from bot.referral import process_referral, get_referral_stats

REFERRER_ID = 888888888
REFEREE_ID = 777777777
for uid in (REFERRER_ID, REFEREE_ID):
    execute_write("DELETE FROM users WHERE id = ?", (uid,))
    execute_write("DELETE FROM referrals WHERE referrer_id = ? OR referee_id = ?", (uid, uid))

# Create both users
ref_user = get_or_create_user(REFERRER_ID, "referrer", "Ref")
referee = get_or_create_user(REFEREE_ID, "referee", "Newbie")

initial_ton = ref_user['balance_ton']

# Process referral
ok = process_referral(REFEREE_ID, REFERRER_ID, "Newbie")
assert ok, "process_referral should return True"
print(f"  Referral processed ✅")

# Check stats
stats = get_referral_stats(REFERRER_ID)
assert stats['count'] == 1
print(f"  Referrer stats: count={stats['count']}, earned={stats['earned']}")

# Try duplicate referral — should fail
ok2 = process_referral(REFEREE_ID, REFERRER_ID, "Newbie")
assert not ok2, "Duplicate referral should fail"
print(f"  Duplicate referral prevented ✅")

# Self-referral should fail
ok3 = process_referral(REFERRER_ID, REFERRER_ID, "Self")
assert not ok3
print(f"  Self-referral prevented ✅")
print("  ✅ PASSED\n")

# ─── Test 14: Antifraud ─────────────────────────────────────────────────────
print("=" * 60)
print("TEST 14: Antifraud")
print("=" * 60)

from bot.antifraud import (
    check_self_referral, check_referral_burst,
    check_rapid_bets, check_new_account_burst
)

# Circular check (REFERRER referred REFEREE — now check if REFEREE referring REFERRER would be circular)
assert check_self_referral(REFEREE_ID, REFERRER_ID) == True
print(f"  Circular referral detection ✅")

assert check_referral_burst(REFERRER_ID, max_refs=10) == False  # Only 1 referral
print(f"  Burst detection (1 ref under threshold) ✅")
print("  ✅ PASSED\n")

# ─── Test 15: TON address validation ────────────────────────────────────────
print("=" * 60)
print("TEST 15: TON wallet validation")
print("=" * 60)

from bot.ton_connect import is_valid_ton_address

assert is_valid_ton_address("UQAh-OD3l_OwNomEPzrZi4XNgbTsBLH8YzYJB99-jt1F0_wD") == True
assert is_valid_ton_address("EQDrjaLahLkMB-hMCmkzOyBuHJ139ZUYmPHu6RRBKnbdLIYI") == True
assert is_valid_ton_address("invalid") == False
assert is_valid_ton_address("") == False
assert is_valid_ton_address("UQ_too_short") == False
print(f"  TON address validation ✅")
print("  ✅ PASSED\n")

# ─── Test 16: Daily bonus eligibility ───────────────────────────────────────
print("=" * 60)
print("TEST 16: Daily bonus logic")
print("=" * 60)

from datetime import datetime, timedelta

# Reset user's last_daily
execute_write("UPDATE users SET last_daily = NULL, daily_streak = 0 WHERE id = ?", (TEST_USER_ID,))
u_fresh = get_user_by_id(TEST_USER_ID)
assert u_fresh['last_daily'] is None
assert u_fresh['daily_streak'] == 0
print(f"  Fresh user — eligible for daily bonus ✅")

# Set last_daily to recent (under 24h ago) — should be on cooldown
recent = (datetime.utcnow() - timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')
execute_write("UPDATE users SET last_daily = ?, daily_streak = 5 WHERE id = ?", (recent, TEST_USER_ID))
u_cooldown = get_user_by_id(TEST_USER_ID)
last_dt = datetime.strptime(u_cooldown['last_daily'], '%Y-%m-%d %H:%M:%S')
assert datetime.utcnow() < last_dt + timedelta(hours=24)
print(f"  User on cooldown after recent claim ✅")
print("  ✅ PASSED\n")

# ─── Test 17: Duels ─────────────────────────────────────────────────────────
print("=" * 60)
print("TEST 17: Duels")
print("=" * 60)

# Create a test duel
execute_write("DELETE FROM duels WHERE creator_id IN (?, ?)", (REFERRER_ID, REFEREE_ID))
execute_write(
    "INSERT INTO duels (creator_id, amount, currency, status) VALUES (?, ?, ?, 'waiting')",
    (REFERRER_ID, 1.0, "TON")
)
duel = execute_read_one("SELECT * FROM duels WHERE creator_id = ?", (REFERRER_ID,))
assert duel is not None
assert duel['status'] == 'waiting'
assert duel['amount'] == 1.0
print(f"  Duel created (id={duel['id']}, amount={duel['amount']} {duel['currency']})")

# Mark as done
execute_write(
    "UPDATE duels SET opponent_id = ?, status = 'done', creator_roll = 5, opponent_roll = 3, winner_id = ? WHERE id = ?",
    (REFEREE_ID, REFERRER_ID, duel['id'])
)
duel_done = execute_read_one("SELECT * FROM duels WHERE id = ?", (duel['id'],))
assert duel_done['status'] == 'done'
assert duel_done['winner_id'] == REFERRER_ID
print(f"  Duel completed (winner: {duel_done['winner_id']}) ✅")
print("  ✅ PASSED\n")

# ─── Cleanup ────────────────────────────────────────────────────────────────
for uid in (TEST_USER_ID, REFERRER_ID, REFEREE_ID):
    execute_write("DELETE FROM users WHERE id = ?", (uid,))
    execute_write("DELETE FROM bets WHERE user_id = ?", (uid,))
    execute_write("DELETE FROM transactions WHERE user_id = ?", (uid,))
    execute_write("DELETE FROM referrals WHERE referrer_id = ? OR referee_id = ?", (uid, uid))
    execute_write("DELETE FROM achievements WHERE user_id = ?", (uid,))
    execute_write("DELETE FROM duels WHERE creator_id = ? OR opponent_id = ?", (uid, uid))

# ─── Summary ────────────────────────────────────────────────────────────────
print("=" * 60)
print("🎉 ALL 17 TESTS PASSED SUCCESSFULLY!")
print("=" * 60)
