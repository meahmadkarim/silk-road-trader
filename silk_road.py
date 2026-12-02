"""Silk Road Trader, a terminal trading game."""

import random
from pathlib import Path


TOWNS = ["Kashgar", "Tash Rabat", "Naryn", "Osh", "Samarkand"]
GOODS = ["silk", "tea", "spices", "felt"]
BASE_PRICES = {
    "Kashgar": {"silk": 40, "tea": 15, "spices": 60, "felt": 35},
    "Tash Rabat": {"silk": 55, "tea": 20, "spices": 70, "felt": 25},
    "Naryn": {"silk": 65, "tea": 25, "spices": 80, "felt": 15},
    "Osh": {"silk": 75, "tea": 30, "spices": 65, "felt": 30},
    "Samarkand": {"silk": 90, "tea": 35, "spices": 50, "felt": 45},
}
CARGO_LIMIT = 20
MAX_DAYS = 30
SCORE_FILE = Path(__file__).with_name("high_scores.txt")


def make_prices(town):
    """Roll each price once for this visit."""
    prices = {}
    for item, base in BASE_PRICES[town].items():
        prices[item] = round(base * random.uniform(0.8, 1.2))
    return prices


def new_player(name):
    """Pack an empty horse for the first day in Naryn."""
    return {
        "name": name, "day": 1, "town": "Naryn", "coins": 500,
        "cargo": dict.fromkeys(GOODS, 0), "prices": make_prices("Naryn"),
    }


def show_status(player):
    """Summarize the player's purse and carrying capacity."""
    used = sum(player["cargo"].values())
    return (f"Day {player['day']} of {MAX_DAYS}   |   {player['town']}   |   "
            f"{player['coins']} coins   |   Cargo {used}/{CARGO_LIMIT}")


def ask_number(text):
    """Return a nonnegative quantity or raise a readable input error."""
    if not text.strip().isdecimal():
        raise ValueError("Enter a whole quantity of 0 or more.")
    try:
        return int(text)
    except ValueError:
        raise ValueError("That quantity is too large.")


def buy(player, item, amount):
    """Check the horse and purse before moving any coins."""
    space = CARGO_LIMIT - sum(player["cargo"].values())
    cost = amount * player["prices"][item]
    if amount > space:
        return f"Your horse has room for {space} more items."
    if cost > player["coins"]:
        return "You do not have enough coins for this purchase."
    player["coins"] -= cost
    player["cargo"][item] += amount
    return f"You bought {amount} {item} for {cost} coins."


def sell(player, item, amount):
    """Exchange owned goods at the current town's price."""
    if amount > player["cargo"][item]:
        return f"You have only {player['cargo'][item]} {item} to sell."
    earnings = amount * player["prices"][item]
    player["cargo"][item] -= amount
    player["coins"] += earnings
    return f"You sold {amount} {item} for {earnings} coins."


def travel_days(town, destination):
    """Count route steps in either direction."""
    return abs(TOWNS.index(destination) - TOWNS.index(town))


def road_event(player):
    """Draw once so at most one event happens per trip."""
    chance = random.random()
    if chance < 0.15:
        lost = player["coins"] // 5
        player["coins"] -= lost
        return f"Bandits took {lost} coins."
    elif chance < 0.25:
        player["day"] += 1
        return "A mountain storm cost one extra day."
    elif chance < 0.32:
        gift = random.randint(20, 60)
        player["coins"] += gift
        return f"A lost traveller paid you {gift} coins for directions."
    elif chance < 0.37:
        player["coins"] += 12
        return "A caravan paid you 12 coins to guide it through the pass."
    elif chance < 0.42:
        toll = min(8, player["coins"])
        player["coins"] -= toll
        return f"The ferry keeper collected {toll} coins at the crossing."
    return "The road was quiet."


def travel(player, destination):
    """Complete the trip and set prices before checking the day limit."""
    if destination not in TOWNS:
        return "Choose a town on the route."
    if destination == player["town"]:
        return "You are already here. Choose another town."
    days = travel_days(player["town"], destination)
    player["day"] += days
    player["town"] = destination
    event = road_event(player)
    player["prices"] = make_prices(destination)
    return f"Arrived in {destination}. Travel time in days: {days}. {event}"


def final_score(player):
    """Value every unsold item at the last market and add the cash."""
    fortune = player["coins"]
    for item, amount in player["cargo"].items():
        fortune += amount * player["prices"][item]
    return fortune


def save_score(name, score):
    """Append one merchant's result beside the script."""
    with SCORE_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{name},{score}\n")


def show_high_scores():
    """Read valid scores and keep the five largest fortunes."""
    scores = []
    try:
        with SCORE_FILE.open(encoding="utf-8", errors="replace") as file:
            for line in file:
                try:
                    name, number = line.strip().rsplit(",", 1)
                    score = int(number)
                except ValueError:
                    continue
                if name.strip() and score >= 0:
                    scores.append((score, name))
    except FileNotFoundError:
        return []
    scores.sort(reverse=True)
    return scores[:5]


def show_market(player):
    """Display the local prices beside the quantities on the horse."""
    print(f"Market in {player['town']}")
    print(f"{'Good':<10}{'Unit price':>10}{'Owned':>8}")
    for item in GOODS:
        print(f"{item:<10}{player['prices'][item]:>10}{player['cargo'][item]:>8}")


def trade(player, action):
    """Show prices before asking for the good and quantity."""
    show_market(player)
    item = input(f"Which good would you like to {action}? ").strip().lower()
    if item not in GOODS:
        print("Choose silk, tea, spices, or felt.")
        return
    try:
        amount = ask_number(input("How many? (0 cancels) "))
    except ValueError as error:
        print(error)
        return
    if amount == 0:
        print("Trade cancelled.")
    elif action == "buy":
        print(buy(player, item, amount))
    else:
        print(sell(player, item, amount))


def choose_destination(player):
    """List the time to each town before the player sets out."""
    print("Destinations and travel times before road events")
    for number, town in enumerate(TOWNS, start=1):
        days = travel_days(player["town"], town)
        print(f"{number}. {town} ({days} days)")
    choice = input("Destination number or name: ").strip().title()
    for number, town in enumerate(TOWNS, start=1):
        if choice in (str(number), town):
            print(travel(player, town))
            return
    print("Choose a town on the route.")


def finish(player):
    """Value the remaining cargo, save the result and print the leaderboard."""
    fortune = final_score(player)
    print(f"\nJourney's end on day {player['day']} in {player['town']}")
    for item, amount in player["cargo"].items():
        price = player["prices"][item]
        print(f"{item}: {amount} x {price} = {amount * price} coins")
    cargo_value = fortune - player["coins"]
    print(f"Cash {player['coins']} + cargo {cargo_value} = final fortune {fortune} coins")
    try:
        save_score(player["name"], fortune)
    except OSError:
        print("Could not save the score. Check folder permissions.")
    print("\nTop five merchants")
    try:
        scores = show_high_scores()
        for rank, (score, name) in enumerate(scores, start=1):
            print(f"{rank}. {name} - {score} coins")
        if not scores:
            print("No scores yet.")
    except OSError:
        print("Could not read the leaderboard.")


def main():
    """Run the terminal menu until the player quits or travels past day 30."""
    print("=== Silk Road Trader ===")
    player = None
    try:
        name = input("What is your name, merchant? ").strip()
        while not name:
            name = input("Enter your merchant's name to begin: ").strip()
        player = new_player(name)
        print(f"Welcome, {name}! You have 30 days to grow your fortune.")
        while player["day"] <= MAX_DAYS:
            print("\n" + show_status(player))
            print("  ".join(f"{item}={amount}" for item, amount in player["cargo"].items()))
            print("1. Market   2. Buy   3. Sell   4. Travel   5. Quit")
            choice = input("Action: ").strip().lower()
            if choice in ("1", "market"):
                show_market(player)
            elif choice in ("2", "buy"):
                trade(player, "buy")
            elif choice in ("3", "sell"):
                trade(player, "sell")
            elif choice in ("4", "travel"):
                choose_destination(player)
            elif choice in ("5", "quit"):
                break
            else:
                print("Enter an action name or a number from 1 to 5.")
    except (EOFError, KeyboardInterrupt):
        print()
    if player is not None:
        finish(player)


if __name__ == "__main__":
    main()
