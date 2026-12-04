# Silk Road Trader

Start in Naryn with an empty cart and a purse of coins. Buy felt at the bazaar, carry it across the mountains, and decide whether the next market is worth another day on the road. Silk Road Trader is an independent Python strategy game for one or two merchants, playable in a terminal or a graphical Pixel Edition.

![A caravan arrives in Osh among market stalls and turquoise domes, with town actions and the merchant’s cargo visible](screenshots/osh-town.png)

*Day 2 in Osh, one day’s journey from Naryn, with eight units of felt to sell.*

## Overview

Build the largest fortune you can before your travel days run out. Six towns trade silk, tea, spices, and felt. Prices stay fixed during a visit and change on arrival. A distant buyer might offer a better price, but a longer trip uses more days, and bandits can take a share of the cash you carry. The town where you finish determines the value of your unsold cargo.

## Game editions

The primary implementation is [silk_road.py](silk_road.py). It runs the complete terminal game and supplies both editions with merchant setup, market prices, road events, base scoring, and a local leaderboard. The Pixel Edition imports those functions and applies its own visit fees and completion rule.

| | Classic Edition | Pixel Edition |
|---|---|---|
| Entry point | [silk_road.py](silk_road.py) | [silk_road_pixel.py](silk_road_pixel.py) |
| Interface | Numbered menus, market tables, and a text route map | Illustrated towns, clickable markets, and an animated caravan |
| Controls | Type an action number or name and answer the prompts | Mouse, keyboard navigation, and editable quantities |
| Travel fees | 50 coins to reuse the same pair of endpoints in either direction | First visit free, then 100 coins per return, up to two returns per town. Starting in Naryn counts as a visit. |
| Score | Cash + local cargo value − debt | Same base. Visit every town twice to keep the full fortune. Otherwise, a positive base is halved and rounded down. |
| Dependencies | Python standard library | pygame-ce, with optional Pillow image scaling |

## Features

- Play solo or share turns locally with a second merchant. Each has a separate purse, cargo, and travel history.
- Carry 20 items, or spend 200 coins to upgrade the cart to 35.
- Borrow up to 200 coins of outstanding principal. Each loan adds 10% interest, rounded up.
- Read a market rumour and check its prediction on arrival. Earn achievements for a profitable sale and for reaching every town.
- Compare the five highest recorded fortunes across both editions.

## Gameplay screenshots

| Trading in Naryn | Planning the trip to Osh |
|---|---|
| ![Market stall showing felt at 15 coins per unit and a three-unit quote](screenshots/market-trading.png) | ![Six towns on the route map with Osh selected and eight units of felt in the cargo manifest](screenshots/route-map.png) |
| Check the unit price, quantity, and space remaining before trading. | Preview the destination and journey length before departing. |

[View the Pixel Edition title screen](screenshots/main-menu.png)

## Technologies

| Technology | Purpose |
|---|---|
| Python | Game rules, terminal input, and turn management |
| pygame-ce | Window, controls, fonts, sprites, and animation |
| Pillow (optional) | Lanczos scaling for detailed artwork |
| Python standard library | `random` rolls prices and events, `pathlib` locates resources and scores, and `unittest` checks game rules |

## Installation

Python **3.12.6 on Windows** is the tested environment. The graphical dependency requires Python 3.10 or later, and the test suite uses a Python 3.11 feature. Pixel needs a graphical desktop. Both editions save scores beside `silk_road.py`, so run the game from a writable checkout.

```sh
git clone https://github.com/meahmadkarim/silk-road-trader.git
cd silk-road-trader
```

Classic is ready to run with Python alone. For Pixel, create a virtual environment in the repository folder:

```sh
python -m venv .venv
```

Activate it with the command for your shell.

| Shell | Command |
|---|---|
| Windows Command Prompt | `.venv\Scripts\activate.bat` |
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| macOS or Linux (bash/zsh) | `source .venv/bin/activate` |

Then install the graphical dependency:

```sh
python -m pip install -r requirements.txt
```

Pixel uses Pygame’s built-in scaling by default in this installation. For optional Lanczos scaling of detailed artwork, run `python -m pip install Pillow==12.2.0` in the same environment.

## Running the game

| Edition | Command | Windows Python launcher |
|---|---|---|
| Classic | `python silk_road.py` | `py silk_road.py` |
| Pixel | `python silk_road_pixel.py` | `py silk_road_pixel.py` |

On Windows, use `py -m pip` for installation if you launch with `py`.

## How to play

1. Choose one or two merchants, select a difficulty, and enter a name for each. Normal starts you with 500 coins and 30 playable days.
2. Open **Market** to check local prices. In Classic, choose **Buy** or **Sell** from the action menu. In Pixel, select a good and quantity at the stall.
3. Choose **Travel** to preview a destination and its fee. Your day advances when you travel. Read the arrival message to see how the road affected your purse or schedule.
4. Check the new prices before selling. On your final playable day you can still trade. Arriving past the limit ends that merchant’s journey.
5. To finish early, use **Quit** in Classic or **Finish Journey** in Pixel. The results include the value of the goods still in your cart and deduct outstanding debt.

| Pixel control | Action |
|---|---|
| Click | Activate a button, edit a field, or select a map stop |
| Tab / Shift+Tab, then Enter | Move focus forward or backward, then activate |
| Left / Right on the map | Preview the previous or next town on the route |
| Escape | Go back, skip the journey animation, or continue from a receipt |
| F11 | Toggle fullscreen |

## Project structure

| File or directory | Responsibility |
|---|---|
| [silk_road.py](silk_road.py) | Classic game and shared mechanics |
| [silk_road_pixel.py](silk_road_pixel.py) | Pixel screens, input, and game loop |
| [caravan_rules.py](caravan_rules.py) | Graphical transactions, visits, and scoring |
| [alpine_art.py](alpine_art.py) | Town scenes, icons, cropping, and scaling |
| [caravan_art.py](caravan_art.py) | Route landmarks and caravan movement |
| [assets/](assets/) | Town, route, sprite, and interface artwork |
| [screenshots/](screenshots/) | Original game captures |
| [test_alpine_rules.py](test_alpine_rules.py) | Automated gameplay and persistence tests |
| [requirements.txt](requirements.txt) | Required Pixel Edition package |

For the data structures, execution flow, and rendering details, see the [architecture guide](ARCHITECTURE.md).

## Author

**Ahmad Karim**

[GitHub](https://github.com/meahmadkarim)

## Credits

Game artwork by Ahmad Karim. The gameplay screenshots were captured in the Pixel Edition.

The Pixel Edition uses pygame-ce (LGPL v2.1) and optionally Pillow (MIT-CMU). On Windows it looks for the installed Segoe UI and Franklin Gothic Demi Condensed fonts. [pygame-ce](https://pyga.me/docs/) · [Pillow](https://pillow.readthedocs.io/en/stable/about.html)
