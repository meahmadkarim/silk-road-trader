"""Silk Road Trader, a terminal trading game."""

import random
import unicodedata
from pathlib import Path


TOWNS = ["Kashgar", "Tash Rabat", "Naryn", "Osh", "Samarkand", "Bukhara"]
GOODS = ["silk", "tea", "spices", "felt"]
BASE_PRICES = {
    "Kashgar": {"silk": 40, "tea": 15, "spices": 60, "felt": 35},
    "Tash Rabat": {"silk": 55, "tea": 20, "spices": 70, "felt": 25},
    "Naryn": {"silk": 65, "tea": 25, "spices": 80, "felt": 15},
    "Osh": {"silk": 75, "tea": 30, "spices": 65, "felt": 30},
    "Samarkand": {"silk": 90, "tea": 35, "spices": 50, "felt": 45},
    # Bukhara supplies cheap spices and pays well for imported felt.
    "Bukhara": {"silk": 70, "tea": 28, "spices": 32, "felt": 60},
}
# Bandit and storm chances are percentages. The other events use 7%, 5%, 5%.
MODES = {
    "Easy": {"coins": 650, "days": 30, "bandits": 8, "storm": 5},
    "Normal": {"coins": 500, "days": 30, "bandits": 15, "storm": 10},
    "Hard": {"coins": 350, "days": 25, "bandits": 22, "storm": 15},
}
REPEAT_FEE = 50
ACHIEVEMENTS = {
    "First Profit": "Sell a unit above its original purchase price.",
    "Visited Every Town": "Stop in all six towns, including Naryn.",
}
ACTIONS = ["Market", "Buy", "Sell", "Travel", "Quit", "Map", "Bank", "Cart",
           "Market News", "Achievements", "End Turn"]
SCORE_FILE = Path(__file__).with_name("high_scores.txt")


def make_prices(town):
    """Roll each price once for this visit."""
    prices = {}
    for item, base in BASE_PRICES[town].items():
        prices[item] = round(base * random.uniform(0.8, 1.2))
    return prices


def displayable_text(text):
    """Exclude control characters, lone surrogates, and line separators."""
    return all(unicodedata.category(char) not in ("Cc", "Cs", "Zl", "Zp") for char in text)


def valid_name(name):
    return isinstance(name, str) and bool(name.strip()) and displayable_text(name)


def new_player(name, mode="Normal"):
    """Give each merchant a separate purse, inventory and travel history."""
    if not valid_name(name):
        raise ValueError("Enter a merchant name without control characters.")
    return {
        "name": name, "mode": mode, "day": 1, "town": "Naryn",
        "coins": MODES[mode]["coins"], "prices": make_prices("Naryn"),
        "capacity": 20, "cargo": dict.fromkeys(GOODS, 0),
        "costs": {item: [] for item in GOODS}, "routes": set(),
        "visited": {"Naryn"}, "achievements": [], "principal": 0, "interest": 0,
        "rumour": None, "read_news": False, "finished": False, "score_saved": False,
    }


def debt(player):
    """Include the once-only interest in the outstanding balance."""
    return player["principal"] + player["interest"]


def show_status(player):
    """Print the purse and travel clock above the merchant's load."""
    limit = MODES[player["mode"]]["days"]
    line = (f"{player['name']} | {player['town']} | Day {player['day']}/{limit}"
            f" | {player['coins']} coins")
    if debt(player):
        line += f" | Debt {debt(player)}"
    print("\n" + line)
    used = sum(player["cargo"].values())
    goods = "  ".join(f"{item}={amount}" for item, amount in player["cargo"].items())
    print(f"Cargo {used}/{player['capacity']} | {goods}")


def ask_number(text):
    """Return a nonnegative quantity or raise a readable input error."""
    if not text.strip().isdecimal():
        raise ValueError("Enter a whole quantity of 0 or more.")
    try:
        return int(text)
    except ValueError:
        raise ValueError("That quantity is too large.")


def unlock(player, title):
    """Announce an achievement the first time this merchant earns it."""
    if title not in player["achievements"]:
        player["achievements"].append(title)
        print(f"Achievement unlocked: {title}")


def trade(player, action):
    """Complete a trade only after checking the purse, load and quantity."""
    if action not in ("Buy", "Sell"):
        print("Choose Buy or Sell.")
        return False
    show_market(player)
    item = input(f"Which good to {action.lower()}? (0 cancels) ").strip().lower()
    if item == "0":
        return False
    if item not in GOODS:
        print("Choose silk, tea, spices, or felt.")
        return False
    amount = ask_number(input("How many? (0 cancels) "))
    if amount == 0:
        return False
    price = player["prices"][item]
    total = amount * price
    costs = player["costs"][item]
    if action == "Buy":
        space = player["capacity"] - sum(player["cargo"].values())
        if amount > space:
            print(f"Your cart has room for {space} more items.")
            return False
        if total > player["coins"]:
            print("You do not have enough coins.")
            return False
        player["coins"] -= total
        player["cargo"][item] += amount
        costs.extend([price] * amount)
        print(f"Bought {amount} {item} at {price} each = {total} coins.")
    else:
        if amount > player["cargo"][item]:
            print(f"You have only {player['cargo'][item]} {item}.")
            return False
        player["coins"] += total
        player["cargo"][item] -= amount
        print(f"Sold {amount} {item} at {price} each = {total} coins.")
        if price > min(costs[:amount]):
            unlock(player, "First Profit")
        del costs[:amount]  # Sell the oldest units first.
    return True


def travel_days(town, destination):
    """Count route steps in either direction."""
    return abs(TOWNS.index(destination) - TOWNS.index(town))


def road_event(player):
    """Draw once so at most one event happens per trip."""
    mode = MODES[player["mode"]]
    storm_end = mode["bandits"] + mode["storm"]
    chance = random.randrange(100)
    if chance < mode["bandits"]:
        lost = player["coins"] // 5
        player["coins"] -= lost
        return f"Bandits took {lost} coins."
    elif chance < storm_end:
        player["day"] += 1
        return "A mountain storm cost one extra day."
    elif chance < storm_end + 7:
        gift = random.randint(20, 60)
        player["coins"] += gift
        return f"A lost traveller paid you {gift} coins for directions."
    elif chance < storm_end + 12:
        player["coins"] += 12
        return "A caravan paid you 12 coins to guide it through the pass."
    elif chance < storm_end + 17:
        toll = min(8, player["coins"])
        player["coins"] -= toll
        return f"The ferry keeper collected {toll} coins at the crossing."
    return "The road was quiet."


def route_key(start, destination):
    """Use the same pair of endpoints in either direction."""
    return tuple(sorted([start, destination]))


def route_fee(player, destination):
    """Charge a flat fee only for a pair this merchant already travelled."""
    if route_key(player["town"], destination) in player["routes"]:
        return REPEAT_FEE
    return 0


def market_news(player):
    """Reading fresh news on a later visit replaces any unresolved prediction."""
    if not player["read_news"]:
        if player["rumour"]:
            print("Today's news replaces your earlier rumour.")
        town = random.choice([town for town in TOWNS if town != player["town"]])
        item = random.choice(GOODS)
        player["rumour"] = {"town": town, "item": item, "price": player["prices"][item],
                            "higher": random.choice([True, False])}
        player["read_news"] = True
    news = player["rumour"]
    prediction = "higher than" if news["higher"] else "at or below"
    print(f"Rumour: {news['item']} in {news['town']} will sell {prediction} {news['price']} coins.")
    print("Check on arrival. Reading fresh news elsewhere replaces this rumour.")


def check_rumour(player):
    """Settle the active prediction against the normal arrival price."""
    news = player["rumour"]
    if news and news["town"] == player["town"]:
        price = player["prices"][news["item"]]
        correct = (price > news["price"]) == news["higher"]
        verdict = "correct" if correct else "wrong"
        print(f"Rumour {verdict}: {news['item']} sells for {price}; reference {news['price']}.")
        player["rumour"] = None


def travel(player, destination):
    """Check the fare before committing any part of the journey."""
    start = player["town"]
    if destination not in TOWNS or destination == start:
        print("Choose a different town on the route.")
        return False
    fee = route_fee(player, destination)
    if player["coins"] < fee:
        print(f"This route costs {fee} coins. You have {player['coins']}.")
        return False
    player["coins"] -= fee
    player["routes"].add(route_key(start, destination))
    player["day"] += travel_days(start, destination)
    player["town"] = destination
    event = road_event(player)
    player["prices"] = make_prices(destination)
    print(f"Arrived in {destination} on day {player['day']}.")
    print(f"Route fee: {fee} coins")
    print(f"Road event: {event}")
    check_rumour(player)
    player["read_news"] = False
    player["visited"].add(destination)
    if len(player["visited"]) == len(TOWNS):
        unlock(player, "Visited Every Town")
    return True


def choose_destination(player):
    """Preview the travel time and exact fare for every destination."""
    print(f"{'Destination':<25}{'Days':>4}{'Route Fee':>13}")
    for number, town in enumerate(TOWNS, start=1):
        label = f"{number}. {town}"
        if town == player["town"]:
            print(f"{label + ' (current)':<25}{'-':>4}{'-':>13}")
        else:
            days = travel_days(player["town"], town)
            fare = f"{route_fee(player, town)} coins"
            print(f"{label:<25}{days:>4}{fare:>13}")
    choice = input("Destination number or name (0 cancels): ").strip().title()
    if choice == "0":
        return False
    for number, town in enumerate(TOWNS, start=1):
        if choice in (str(number), town):
            return travel(player, town)
    print("Choose a town on the route.")
    return False


def confirmed():
    """Require an explicit yes before spending or borrowing."""
    return input("Confirm? (y/N) ").strip().lower() in ("y", "yes")


def bank(player):
    """Preview a loan or interest-first repayment before changing balances."""
    cash = player["coins"]
    principal = player["principal"]
    interest = player["interest"]
    print(f"Cash {cash} | Principal {principal} | Interest {interest} | Total due {debt(player)}")
    print("Principal limit: 200 coins. Each loan adds 10% interest, rounded up.")
    action = input("1. Borrow   2. Repay   0. Cancel: ").strip().lower()
    if action == "0":
        return False
    if action not in ("1", "borrow", "2", "repay"):
        print("Choose Borrow or Repay.")
        return False
    amount = ask_number(input("Amount (0 cancels): "))
    if amount == 0:
        return False
    if action in ("1", "borrow"):
        if principal + amount > 200:
            print("This would exceed the 200-coin principal limit.")
            return False
        cash += amount
        principal += amount
        interest += (amount + 9) // 10
    else:
        if amount > debt(player) or amount > cash:
            print("Repayment must fit both your cash and your outstanding debt.")
            return False
        cash -= amount
        interest_paid = min(amount, interest)
        interest -= interest_paid
        principal -= amount - interest_paid
    print(f"After: cash {cash} | principal {principal} | interest {interest} | total due {principal + interest}")
    if not confirmed():
        return False
    player.update(coins=cash, principal=principal, interest=interest)
    print("Bank transaction complete.")
    return True


def upgrade_cart(player):
    """Sell one capacity upgrade per merchant."""
    if player["capacity"] == 35:
        print("You already own the 35-item cart.")
        return False
    print("Upgrade from 20 to 35 items for 200 coins.")
    if player["coins"] < 200:
        print("You do not have enough coins.")
        return False
    if not confirmed():
        return False
    player["coins"] -= 200
    player["capacity"] = 35
    print("Cart upgraded to 35 items.")
    return True


def final_score(player):
    """Value every unsold item at the last market and add the cash."""
    fortune = player["coins"]
    for item, amount in player["cargo"].items():
        fortune += amount * player["prices"][item]
    return fortune - debt(player)


def save_score(name, score, mode):
    """Append the difficulty after the original name and score fields."""
    if not valid_name(name) or type(score) is not int or mode not in MODES:
        raise ValueError("Invalid merchant name, score, or difficulty.")
    record = f"{name},{score},{mode}\n".encode("utf-8")
    with SCORE_FILE.open("a+b") as file:
        if file.tell():
            file.seek(-1, 2)
            if file.read(1) not in (b"\n", b"\r"):
                record = b"\n" + record
        file.write(record)


def record_fortune(player, fortune):
    """A failed write can be retried after the journey ends."""
    if not player["score_saved"]:
        save_score(player["name"], fortune, player["mode"])
        player["score_saved"] = True


def show_high_scores():
    """Read valid scores and keep the five largest fortunes."""
    scores = []
    try:
        with SCORE_FILE.open(encoding="utf-8", errors="replace") as file:
            for line in file:
                try:
                    name, number = line.strip().rsplit(",", 1)
                    mode = "Legacy"
                    if number in MODES:
                        mode = number
                        name, number = name.rsplit(",", 1)
                    score = int(number)
                except ValueError:
                    continue
                if valid_name(name):
                    scores.append((score, name, mode))
    except FileNotFoundError:
        return []
    scores.sort(reverse=True)
    return scores[:5]


def show_market(player):
    """Display the local prices beside the quantities on the horse."""
    print(f"Market in {player['town']}")
    print(f"{'Good':<10}{'Unit Price':>10}{'Owned':>8}")
    for item in GOODS:
        print(f"{item:<10}{player['prices'][item]:>10}{player['cargo'][item]:>8}")


def finish(player):
    """Record one final fortune and show how it was calculated."""
    if player["score_saved"]:
        return
    player["finished"] = True
    fortune = final_score(player)
    cargo = fortune - player["coins"] + debt(player)
    print(f"\n--- {player['name']}: journey's end in {player['town']} ---")
    print(f"Cash {player['coins']} + cargo {cargo} - unpaid debt {debt(player)}")
    print(f"Final fortune: {fortune} coins")
    print("Achievements:", ", ".join(player["achievements"]) or "None")
    try:
        record_fortune(player, fortune)
    except OSError:
        print("Could not save the score. Check folder permissions.")


def take_turn(player):
    """Return True only when the turn passes to the next merchant."""
    show_status(player)
    print("1. Market   2. Buy   3. Sell   4. Travel   5. Quit")
    print("6. Map   7. Bank   8. Cart   9. Market News   10. Achievements   11. End Turn")
    choice = input("Action: ").strip().title()
    if choice in [str(n) for n in range(1, len(ACTIONS) + 1)]:
        choice = ACTIONS[int(choice) - 1]
    if choice == "Market":
        show_market(player)
    elif choice in ("Buy", "Sell"):
        return trade(player, choice)
    elif choice == "Travel":
        return choose_destination(player)
    elif choice == "Quit":
        finish(player)
        return True
    elif choice == "Map":
        print(" --- ".join(f"[{t}]" if t == player["town"] else t for t in TOWNS))
    elif choice == "Bank":
        return bank(player)
    elif choice == "Cart":
        return upgrade_cart(player)
    elif choice == "Market News":
        market_news(player)
    elif choice == "Achievements":
        for title, condition in ACHIEVEMENTS.items():
            mark = "x" if title in player["achievements"] else " "
            print(f"[{mark}] {title}: {condition}")
    elif choice == "End Turn":
        return True
    else:
        print("Enter a listed action number or name.")
    return False


def setup():
    """Choose a shared difficulty and create the merchants."""
    count = input("1. Single-player   2. Two-player: ").strip()
    while count not in ("1", "2"):
        count = input("Enter 1 or 2: ").strip()
    for number, (mode, rules) in enumerate(MODES.items(), start=1):
        print(f"{number}. {mode:<7} {rules['coins']} coins   {rules['days']} playable days")
    mode = input("Difficulty number or name: ").strip().title()
    while mode not in MODES:
        if mode in ("1", "2", "3"):
            mode = list(MODES)[int(mode) - 1]
        else:
            mode = input("Choose Easy, Normal, or Hard: ").strip().title()
    players = []
    for number in range(1, int(count) + 1):
        name = input(f"Merchant {number} name: ").strip()
        while not valid_name(name):
            name = input("Enter a merchant name without control characters: ").strip()
        players.append(new_player(name, mode))
    return players


def main():
    """Alternate completed turns and compare fortunes after both journeys end."""
    print("=== SILK ROAD TRADER ===")
    print("Grow your fortune before time runs out. Cash and cargo count, less debt.")
    try:
        players = setup()
    except (EOFError, KeyboardInterrupt):
        return
    active = 0
    while not all(p["finished"] for p in players):
        player = players[active]
        try:
            completed = take_turn(player)
        except ValueError as error:
            print(error)
            continue
        except (EOFError, KeyboardInterrupt):
            print()
            finish(player)
            completed = True
        if player["day"] > MODES[player["mode"]]["days"]:
            finish(player)
        if completed:
            other = (active + 1) % len(players)
            if not players[other]["finished"]:
                active = other
    if len(players) == 2:
        first, second = players
        for player in players:
            print(f"{player['name']}: {final_score(player)} coins")
        if final_score(first) == final_score(second):
            print("The merchants tied!")
        else:
            winner = max(players, key=final_score)
            print(f"Winner: {winner['name']}")
    for player in players:
        if not player["score_saved"]:
            try:
                record_fortune(player, final_score(player))
            except OSError:
                print(f"Could not save the score for {player['name']}.")
    print("\n--- Top five merchants ---")
    try:
        for rank, (score, name, mode) in enumerate(show_high_scores(), start=1):
            print(f"{rank}. {name} ({mode}) - {score} coins")
    except OSError:
        print("Could not read the leaderboard.")


if __name__ == "__main__":
    main()
