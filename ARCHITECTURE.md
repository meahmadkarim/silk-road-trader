# Silk Road Trader — Architecture

[silk_road.py](silk_road.py) runs the Classic Edition independently. Importing it gives the Pixel Edition access to the same merchant data, prices, events, and score storage without starting a terminal session. The graphical entry point owns its window and screens. Its supporting modules handle transactions, visit rules, image preparation, and caravan movement. Merchant state lives in memory for one game. Completed scores persist across games.

## System architecture

Arrows show which component imports a module, uses data, or accesses a file.

```mermaid
flowchart TD
    Pixel["silk_road_pixel.py · Game"] -->|imports| Classic["silk_road.py · Classic entry point"]
    Pixel -->|imports| Rules["caravan_rules.py"]
    Rules -->|imports| Classic
    Pixel -->|imports| Alpine["alpine_art.py"]
    Pixel -->|imports| Caravan["caravan_art.py"]
    Alpine -->|loads scenes and icons| Assets["assets/"]
    Caravan -->|loads sprite sheet| Assets
    Pixel -->|loads valley scenery| Assets
    Classic -->|creates and updates| Player["Merchant dictionary"]
    Rules -->|extends and updates| Player
    Pixel -->|reads and updates| Player
    Classic -->|reads and appends| Scores["high_scores.txt"]
```

## Module responsibilities

| Module | Responsibility | Important functions or classes |
|---|---|---|
| [silk_road.py](silk_road.py) | Owns town and difficulty tables, creates merchants, runs Classic turns and transactions, resolves shared events, and reads and writes both editions’ scores. | `main`, `new_player`, `take_turn`, `trade`, `travel`, `road_event`, `final_score`, `record_fortune` |
| [silk_road_pixel.py](silk_road_pixel.py) | Connects screen controls to the active merchant and draws the result. | `Game.run`, `Game.open`, `Game.handle`, `Game.draw`, `Game.depart` |
| [caravan_rules.py](caravan_rules.py) | Implements Pixel trades, loan quotes, destination visits, and the completion deduction. Captures printed notices from shared rules for display. | `exchange`, `loan_quote`, `passage`, `travel`, `score`, `messages` |
| [alpine_art.py](alpine_art.py) | Loads town originals and fallbacks, extracts navigation signs, and prepares artwork for a target rectangle. | `town_scenes`, `navigation_icons`, `cover`, `resample` |
| [caravan_art.py](caravan_art.py) | Defines the displayed road, extracts landmarks and walking poses, and calculates positions along its bends. | `map_sprites`, `road_position` |
| [test_alpine_rules.py](test_alpine_rules.py) | Exercises shared mechanics and Pixel rules using isolated merchants, controlled rolls, and temporary scores. | `AlpineRules` |

## Primary Python implementation

`TOWNS` stores six stops in route order. `GOODS` names the four tradable items, `BASE_PRICES` maps each town to its prices, and `MODES` supplies starting cash, day limits, and risk settings. These tables let the market and travel menus use the same data as the calculations behind them.

`setup` chooses the merchant count and difficulty, validates names, and calls `new_player`. Each turn, `take_turn` displays status and accepts an action name or number. `ask_number` parses whole nonnegative quantities. Browsing a market or cancelling a purchase keeps the same merchant active. A completed action or **End Turn** passes control to the next unfinished merchant. `main` handles end-of-input, the day limit, and the final comparison.

## Game execution flow

```mermaid
flowchart TD
    Start["Classic main"] --> Setup["Set up merchants"]
    Setup --> Turn["Show active merchant and choose action"]
    Turn -->|Market or information| Turn
    Turn -->|Buy or sell| Trade["Check item, quantity, cash and cargo"]
    Trade -->|Rejected or cancelled| Turn
    Trade -->|Completed| Next["Select next unfinished merchant"]
    Turn -->|Travel| Trip["Validate destination and fee"]
    Trip -->|Rejected| Turn
    Trip -->|Accepted| Arrival["Pay fare, advance day, resolve event and roll arrival prices"]
    Arrival --> Limit{"Past day limit?"}
    Limit -->|No| Next
    Limit -->|Yes| Finish["Calculate fortune and attempt score write"]
    Turn -->|Quit| Finish
    Turn -->|Bank or cart| Confirm{"Transaction completed?"}
    Confirm -->|No| Turn
    Confirm -->|Yes| Next
    Turn -->|End Turn| Next
    Finish --> Done{"All merchants finished?"}
    Done -->|No| Next
    Next --> Turn
    Done -->|Yes| Results["Retry pending scores and show leaderboard"]
```

In Pixel, **New Game** opens setup. Town buttons open screens, and successful transactions produce receipts. `Game.depart` settles travel before starting the animation. Skipping it opens the same arrival receipt. `Game.advance` handles the handoff or opens results when every merchant has finished.

## Player state management

Each merchant owns a separate dictionary. Named goods make cargo and price lookups direct. Lists retain purchase order, while sets record distinct towns and routes.

| Field | Type | Purpose |
|---|---|---|
| `name`, `mode`, `town` | strings | Identity, difficulty, and present market |
| `day`, `coins`, `capacity` | integers | Travel clock, available cash, and cargo limit |
| `cargo`, `prices` | dictionaries of integers | Quantity owned and current unit price for each good |
| `costs` | dictionary of lists | Purchase price of each remaining unit, oldest first |
| `routes`, `visited` | sets | Classic endpoint pairs used and distinct towns reached |
| `principal`, `interest` | integers | Outstanding parts of a loan |
| `rumour`, `read_news` | dictionary or `None`, boolean | Active prediction and whether news was read this visit |
| `achievements` | list | Awards already earned |
| `finished`, `score_saved` | booleans | Journey completion and successful score recording |
| `visits` | dictionary of integers | Pixel-only count per destination, starting at one for Naryn |

A new Normal merchant has these initial values, shown as a subset of the dictionary.

```python
{"town": "Naryn", "day": 1, "coins": 500, "capacity": 20,
 "cargo": {"silk": 0, "tea": 0, "spices": 0, "felt": 0}}
```

## Trading and economics

- **Local unit price** = `round(base * random.uniform(0.8, 1.2))`, rolled per good at setup and on arrival.
- **Purchase cost or sale revenue** = quantity × current unit price. **Free space** = capacity − total units carried.
- **Base fortune** = coins + sum of each quantity × its final local price − principal − interest.

Classic’s `trade` and Pixel’s `exchange` validate a transaction before updating cash and cargo. Selling removes the oldest purchase costs first. A sale unlocks **First Profit** if any unit sold fetched more than its original price. `bank` and `loan_quote` add interest once per loan, rounding 10% upward, and apply repayments to interest first.

Classic records the base fortune. Pixel’s `score` halves a positive base with integer division while any town has fewer than two visits. A zero or negative base carries through unchanged.

## Travel and random events

Travel days equal the absolute difference between town indices. Classic charges 50 coins for a previously used endpoint pair. Pixel checks the destination’s visit count, charges 100 coins for each return, and blocks a fourth visit. Rejected travel preserves the current day, purse, and prices.

One roll from 0 through 99 selects an outcome. Bandits take one fifth of cash, rounded down. A storm adds one day. A traveller pays 20–60 coins, guiding a caravan pays 12, and the ferry takes up to 8.

| Difficulty | Starting coins | Last playable day | Bandits | Storm | Traveller | Guide | Ferry | Quiet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Easy | 650 | 30 | 8% | 5% | 7% | 5% | 5% | 70% |
| Normal | 500 | 30 | 15% | 10% | 7% | 5% | 5% | 58% |
| Hard | 350 | 25 | 22% | 15% | 7% | 5% | 5% | 46% |

Arrival settles the event and generates destination prices before scoring. A merchant may trade on the last playable day. An arrival beyond it ends the journey, including when a storm causes the overrun.

## Graphical implementation

`Game` opens a resizable pygame-ce window. `run` targets 60 frames per second, advances journey time, draws the active page, dispatches events, and presents the frame. Buttons register a rectangle and an action. Mouse positions map into the same 640 × 360 logical layout used by keyboard focus. After a click or keypress, fresh hit targets keep input aligned with the visible screen.

The map uses six landmark sprites and two alternating walking poses. Westbound journeys use mirrored poses. `road_position` interpolates along the displayed segments using elapsed journey time. Receipts show the outcome already stored in the merchant dictionary.

## Asset management and rendering

Assets resolve relative to the modules. `town_scenes` retains six source surfaces, loading a tile from `towns.png` if a dedicated scene is missing. Navigation signs come from `alpine-reference.png`. The window fits the logical aspect ratio and draws text with fonts sized for the viewport.

`Game.stamp` keys scaled artwork by source surface, source and destination sizes, fit or cover mode, and crop focus. On a cache miss, it scales from the original. Detailed images use Pillow’s Lanczos filter when available or Pygame’s smooth scaling otherwise. Small enlarged icons use nearest-neighbor scaling. Resizing clears the artwork and font caches. Returning to a town therefore reuses the correct image or rebuilds it from its source without accumulating blur.

## Data persistence

Both editions append UTF-8 records to `high_scores.txt` beside `silk_road.py`. A fictional record looks like this:

```text
Juniper,430,Normal
```

`save_score` creates a missing file and separates the new row if the old file lacks a final newline. `show_high_scores` parses from the right so names can contain commas, accepts older two-field records, and skips malformed rows. A missing file yields an empty leaderboard. Sorting descending by score, then name and mode for ties, yields the top five. A failed write leaves the score pending for a retry at results.

## Testing

From the project directory, run the seven tests with Python 3.11 or later.

```sh
python -m unittest discover -v
```

The suite checks a complete trading itinerary, return fees and rejections, event boundaries, debt, multiplayer scores, endgame rounding, malformed records, and save retries. It also checks that invalid transactions leave merchant state intact. Visual sharpness on repeat visits, fullscreen transitions, and mouse or keyboard focus are separate graphical checks.

[Return to the README](README.md)
