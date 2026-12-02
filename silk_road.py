"""Silk Road Trader, a one-window trading game."""

import random
import tkinter as tk
from pathlib import Path
from tkinter import ttk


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
        "finished": False,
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


class GameWindow:
    """Keep the Tk widgets together while the functions above handle the rules."""

    def __init__(self, root):
        """Invite a merchant to start a journey."""
        self.root = root
        root.title("Silk Road Trader")
        self.page = ttk.Frame(root, padding=20)
        self.page.pack(fill="both", expand=True)
        self.player = None
        self.heading("Silk Road Trader")
        ttk.Label(self.page, text="Trade along the Silk Road. Grow your fortune in 30 days.").pack()
        ttk.Label(self.page, text="Merchant's name").pack(pady=(16, 2))
        self.name = ttk.Entry(self.page, width=32)
        self.name.pack()
        self.name.focus_set()
        self.name.bind("<Return>", self.start)
        ttk.Button(self.page, text="Begin journey", command=self.start).pack(pady=8)
        self.notice = tk.StringVar()
        ttk.Label(self.page, textvariable=self.notice, wraplength=490).pack()

    def heading(self, title):
        """Give each screen a visible title."""
        ttk.Label(self.page, text=title, font=("TkDefaultFont", 18, "bold")).pack(anchor="w")

    def clear_page(self):
        """Replace the contents while keeping the same window."""
        for widget in self.page.winfo_children():
            widget.destroy()

    def start(self, event=None):
        """Open the market, status panel and travel controls."""
        name = " ".join(self.name.get().split())
        if not name:
            self.notice.set("Enter your merchant's name to begin.")
            return
        self.player = new_player(name)
        self.clear_page()
        self.heading("Silk Road Trader")
        self.status = ttk.Label(self.page)
        self.status.pack(anchor="w", pady=6)
        self.market = ttk.LabelFrame(self.page, text="Local market", padding=8)
        self.market.pack(fill="x")
        self.rows = {}
        for column, title in enumerate(["Good", "Coins per item", "Owned"]):
            self.market.columnconfigure(column, weight=1)
            ttk.Label(self.market, text=title).grid(row=0, column=column, sticky="w")
        for row, item in enumerate(GOODS, start=1):
            ttk.Label(self.market, text=item.title()).grid(row=row, column=0, sticky="w")
            price = ttk.Label(self.market)
            owned = ttk.Label(self.market)
            price.grid(row=row, column=1, sticky="w")
            owned.grid(row=row, column=2, sticky="w")
            self.rows[item] = (price, owned)
        self.trade_controls()
        self.travel_controls()
        ttk.Label(self.page, textvariable=self.notice, wraplength=490).pack(anchor="w", pady=8)
        ttk.Button(self.page, text="Quit", command=self.finish).pack(anchor="e")
        self.root.protocol("WM_DELETE_WINDOW", self.finish)
        self.notice.set(f"Welcome, {name}! Your journey starts in Naryn with 500 coins.")
        self.refresh()

    def trade_controls(self):
        """Let the merchant choose goods and quantities."""
        panel = ttk.Frame(self.page, padding=(0, 8))
        panel.pack(fill="x")
        ttk.Label(panel, text="Good").grid(row=0, column=0, sticky="w")
        ttk.Label(panel, text="Quantity").grid(row=0, column=1, sticky="w")
        self.good = ttk.Combobox(panel, values=GOODS, state="readonly", width=10)
        self.good.current(0)
        self.good.grid(row=1, column=0)
        self.quantity = ttk.Entry(panel, width=8)
        self.quantity.insert(0, "1")
        self.quantity.grid(row=1, column=1, padx=4)
        ttk.Button(panel, text="Market", command=self.show_market).grid(row=1, column=2)
        ttk.Button(panel, text="Buy", command=lambda: self.trade(buy)).grid(row=1, column=3)
        ttk.Button(panel, text="Sell", command=lambda: self.trade(sell)).grid(row=1, column=4)

    def travel_controls(self):
        """Show the destination and its base travel time together."""
        panel = ttk.LabelFrame(self.page, text="Destination", padding=8)
        panel.pack(fill="x")
        self.destination = ttk.Combobox(panel, values=TOWNS, state="readonly", width=14)
        self.destination.set("Samarkand")
        self.destination.pack(side="left")
        self.destination.bind("<<ComboboxSelected>>", self.preview)
        self.duration = ttk.Label(panel)
        self.duration.pack(side="left", padx=8)
        ttk.Button(panel, text="Travel", command=self.depart).pack(side="right")

    def preview(self, event=None):
        """Count the selected route before a road event can change its length."""
        days = travel_days(self.player["town"], self.destination.get())
        self.duration.config(text=f"{days} day(s) before events")

    def refresh(self):
        """Display the stored prices and updated inventory."""
        self.status.config(text=show_status(self.player))
        for item, (price, owned) in self.rows.items():
            price.config(text=self.player["prices"][item])
            owned.config(text=self.player["cargo"][item])
        self.preview()

    def show_market(self):
        """Look up the selected good in the displayed market."""
        item = self.good.get()
        self.notice.set(f"{item.title()} costs {self.player['prices'][item]} coins per item in {self.player['town']}.")

    def trade(self, action):
        """Validate the quantity before calling buy or sell."""
        try:
            amount = ask_number(self.quantity.get())
        except ValueError as error:
            self.notice.set(str(error))
            return
        if amount == 0:
            self.notice.set("Quantity is zero. Your cargo and coins stay the same.")
            return
        self.notice.set(action(self.player, self.good.get(), amount))
        self.refresh()

    def depart(self):
        """Show the arrival or score the game after day thirty."""
        message = travel(self.player, self.destination.get())
        if self.player["day"] > MAX_DAYS:
            self.finish(message)
        else:
            self.notice.set(message)
            self.refresh()

    def finish(self, message="You ended your journey."):
        """Show the final calculation and record this game only once."""
        player = self.player
        if player["finished"]:
            return
        player["finished"] = True
        self.clear_page()
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)
        self.heading("Journey's end")
        fortune = final_score(player)
        lines = [message, f"Day {player['day']} in {player['town']}", ""]
        for item, amount in player["cargo"].items():
            price = player["prices"][item]
            lines.append(f"{item.title()}: {amount} × {price} = {amount * price} coins")
        cargo_value = fortune - player["coins"]
        lines.append(f"Cash {player['coins']} + cargo {cargo_value} = final fortune {fortune} coins")
        try:
            save_score(player["name"], fortune)
        except OSError:
            lines.append("Could not save the score. Check folder permissions.")
        lines.extend(["", "Top five merchants"])
        try:
            scores = show_high_scores()
            for rank, (score, name) in enumerate(scores, start=1):
                lines.append(f"{rank}. {name} — {score} coins")
            if not scores:
                lines.append("No scores yet.")
        except OSError:
            lines.append("Could not read the leaderboard.")
        ttk.Label(self.page, text="\n".join(lines), wraplength=490).pack(anchor="w", pady=8)
        ttk.Button(self.page, text="Close", command=self.root.destroy).pack(anchor="e")


def main():
    """Hand control to the window until the merchant closes it."""
    root = tk.Tk()
    GameWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
