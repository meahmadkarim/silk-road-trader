"""Trading, travel, loans, and scoring for the Pixel Edition."""
from contextlib import redirect_stdout
from io import StringIO

import silk_road as game


def new_merchant(name, mode):
    """Naryn counts as the first stop even before departure."""
    player = game.new_player(name, mode)
    player["visits"] = dict.fromkeys(game.TOWNS, 0)
    player["visits"]["Naryn"] = 1
    return player


def passage(player, town):
    """Return the fare, visit description and any reason travel is blocked."""
    if town not in game.TOWNS:
        return 0, "", "Choose a town on the route."
    visits = player["visits"][town]
    fee = 100 if visits else 0
    description = ["First visit · Free", "First return · 100 coins",
                   "Final return · 100 coins", "Both return visits used."][visits]
    reason = ""
    if town == player["town"]:
        reason = "You are here. Select another town."
    elif visits == 3:
        reason = description
    elif player["coins"] < fee:
        reason = f"Returning to {town} costs 100 coins. You have {player['coins']}."
    return fee, description, reason


def travel(player, town):
    """Commit one destination visit and settle the event before valuing cargo."""
    fee, _, reason = passage(player, town)
    if reason:
        return False, reason
    player["coins"] -= fee
    player["day"] += game.travel_days(player["town"], town)
    player["town"] = town
    event = game.road_event(player)
    player["visits"][town] += 1
    player["visited"].add(town)
    player["prices"] = game.make_prices(town)
    player["read_news"] = False
    report = [f"Arrival day {player['day']} · {town} visit {player['visits'][town]} of 3",
              f"Visit fee: {fee} coins", "Road event: " + event]
    _, verdict = messages(game.check_rumour, player)
    if verdict:
        report.append(verdict)
    if len(player["visited"]) == len(game.TOWNS):
        _, award = messages(game.unlock, player, "Visited Every Town")
        if award:
            report.append(award)
    return True, "\n".join(report)


def missing_towns(player):
    """List stops still short of two visits in route order."""
    return [town for town in game.TOWNS if player["visits"][town] < 2]


def score(player):
    """Always start with cash plus current cargo minus debt, even on repeat views."""
    base = game.final_score(player)
    if base > 0 and missing_towns(player):
        return base // 2
    return base


def finish(player):
    """Record this merchant once, including any completion deduction."""
    player["finished"] = True
    try:
        game.record_fortune(player, score(player))
    except OSError:
        return "Could not save score. Check folder permissions."
    return ""


def messages(function, *args):
    """Collect printed notices from CLI rules that never ask for input."""
    output = StringIO()
    with redirect_stdout(output):
        result = function(*args)
    return result, output.getvalue().strip()


def exchange(player, item, amount, buying):
    """Move coins and the oldest purchased units together after validation."""
    if item not in game.GOODS or type(buying) is not bool:
        return False, "Choose a listed good and a trade direction."
    if type(amount) is not int or amount <= 0:
        return False, "No trade made."
    price = player["prices"][item]
    total = price * amount
    costs = player["costs"][item]
    if buying:
        space = player["capacity"] - sum(player["cargo"].values())
        if amount > space:
            return False, f"Your cart has room for {space} more items."
        if total > player["coins"]:
            return False, "You do not have enough coins."
        player["coins"] -= total
        player["cargo"][item] += amount
        costs.extend([price] * amount)
        return True, f"Bought {amount} {item} x {price} = {total} coins."
    if amount > player["cargo"][item]:
        return False, f"You own only {player['cargo'][item]} {item}."
    profit = min(costs[:amount]) < price
    del costs[:amount]
    player["coins"] += total
    player["cargo"][item] -= amount
    notice = f"Sold {amount} {item} x {price} = {total} coins."
    if profit:
        _, earned = messages(game.unlock, player, "First Profit")
        if earned:
            notice += "\n" + earned
    return True, notice


def loan_quote(player, amount, borrow):
    """Calculate the exact balances for display and for the confirmation."""
    cash, principal, interest = (player[k] for k in ("coins", "principal", "interest"))
    if type(amount) is not int or amount <= 0:
        raise ValueError("Enter a positive whole amount.")
    if type(borrow) is not bool:
        raise ValueError("Choose Borrow or Repay.")
    if borrow:
        if principal + amount > 200:
            raise ValueError("Outstanding principal cannot exceed 200 coins.")
        cash += amount
        principal += amount
        interest += (amount + 9) // 10
    else:
        if amount > cash or amount > principal + interest:
            raise ValueError("Repayment must fit your cash and total debt.")
        paid_interest = min(amount, interest)
        cash -= amount
        interest -= paid_interest
        principal -= amount - paid_interest
    return dict(coins=cash, principal=principal, interest=interest)
