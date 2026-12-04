"""Silk Road Trader pixel edition. Install pygame-ce, then run this file."""
from functools import partial
import os
import textwrap
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
import pygame as pg

import alpine_art as alpine
import caravan_art as art
import caravan_rules as rules
import silk_road as game

WIDTH, HEIGHT = 640, 360
BACKGROUND, PANEL, EDGE = "#C1E4FA", "#AED7F1", "#5684A7"
INK, ACCENT, SECONDARY = "#102B4C", "#123D77", "#274865"


class Game:
    """Keep screen navigation separate from each merchant's game dictionary."""
    def __init__(self):
        pg.init()
        self.desktop = pg.display.get_desktop_sizes()[0]
        modes = pg.display.list_modes()
        self.fullscreen_size = (1920,1080) if modes != -1 and (1920,1080) in modes else self.desktop
        w, h = self.desktop
        scale = min(2, (w-48)/WIDTH, (h-88)/HEIGHT)
        self.window_size = (int(WIDTH*scale), int(HEIGHT*scale))
        self.window = pg.display.set_mode(self.window_size, pg.RESIZABLE)
        pg.display.set_caption("Silk Road Trader")
        self.scale = 1
        self.terrain = pg.image.load(alpine.ASSETS / "valley.png").convert()
        self.scenes = alpine.town_scenes()
        self.signs = alpine.navigation_icons()
        self.markers, self.walkers = art.map_sprites(alpine.ASSETS / "route-sprites.png")
        self.art_cache = {}
        self.icons = {}
        for item in game.GOODS:
            icon = pg.Surface((16,12),pg.SRCALPHA)
            alpine.good_icon(icon,item,0,0)
            self.icons[item] = icon
        self.emblem = pg.Surface((288,104),pg.SRCALPHA)
        alpine.peaks(self.emblem,0,96,4)
        # Use the actual font files so Windows does not substitute a thin variant.
        fonts = Path(os.environ.get("WINDIR","C:/Windows")) / "Fonts"
        body = fonts / "segoeui.ttf"
        condensed = fonts / "FRADMCN.TTF"
        self.font_specs = {}
        self.font_cache = {}
        self.last_size = None
        def typeface(path, size):
            source = str(path) if path.exists() else pg.font.match_font("dejavusans")
            font = pg.font.Font(source,size)
            self.font_specs[font] = (source,size)
            return font
        self.font = typeface(body,12)
        self.heading = typeface(condensed,24)
        self.heading_small = typeface(condensed,15)
        self.big = typeface(condensed,38)
        self.running = True
        self.full = False
        self.players = []
        self.count, self.mode = 1, "Normal"
        self.names = ["", ""]
        self.active = 0
        self.controls = []
        self.scores = []
        self.elapsed = 0
        self.held = set()
        self.open("title")

    @property
    def player(self):
        return self.players[self.active]

    def open(self, page):
        """Reset temporary form controls without touching prices or game state."""
        self.page, self.notice, self.focus = page, "", 0
        self.field = None
        self.replace = False
        self.amount = "1"
        if page == "market":
            self.item = game.GOODS[0]
        if page == "bank":
            self.borrow = True
        if page == "map":
            self.dest = self.player["town"]
        if page in ("results", "scores"):
            try:
                self.scores = game.show_high_scores()
            except OSError:
                self.scores = []
                self.notice = "Leaderboard could not be read."
        if page == "news":
            _, self.story = rules.messages(game.market_news, self.player)

    def label(self, text, x, y, color=INK, font=None, width=None):
        """Keep long names and old leaderboard entries inside their column."""
        font = font or self.font
        text = str(text)
        if width and len(text) > width:
            text = text[:width] + "..."
        if width and font.size(text)[0] > width:
            while text and font.size(text + "...")[0] > width:
                text = text[:-1]
            text += "..."
        source,points = self.font_specs[font]
        key = (source,max(1,round(points*self.scale)))
        if key not in self.font_cache:
            self.font_cache[key] = pg.font.Font(*key)
        rendered = self.font_cache[key].render(text,True,color)
        self.canvas.blit(rendered,self.point(x,y))

    def lines(self, text, x, y, columns=74):
        for paragraph in text.splitlines():
            for line in textwrap.wrap(paragraph, columns) or [""]:
                self.label(line,x,y)
                y += 15
        return y

    def button(self, title, x, y, w, action, h=23, selected=False, field=None, disabled=False):
        """Draw a shared hit target with focus, hover and availability feedback."""
        rect = pg.Rect(x,y,w,h)
        index = len(self.controls)
        self.controls.append((rect,None if disabled else action,field,title))
        hover = rect.collidepoint(self.logical(pg.mouse.get_pos()))
        primary = selected or title.startswith("Travel") or title in ("Market","Travel","New Game","Begin journey","Buy","Confirm transaction")
        if title:
            fill = "#ACCADF" if disabled else (alpine.BLUE if primary else ("#CFEAFB" if hover else PANEL))
            self.box(fill,rect,border_radius=3)
        self.box(ACCENT if selected or hover else EDGE,rect,2 if selected else 1,border_radius=3)
        if selected or index == self.focus:
            self.box(INK,rect,2,border_radius=3)
            self.box("#F1FAFF",rect.inflate(-4,-4),1,border_radius=2)
        if disabled:
            self.line(INK,(rect.right-9,rect.centery),(rect.right-4,rect.centery))
        if title:
            font = self.heading_small if self.page == "town" else self.font
            color = "#30475C" if disabled else ("#ffffff" if primary else INK)
            offset = 7
            if self.page == "town" and title in self.signs:
                self.stamp(self.signs[title],(x+7,y+4,21,17))
                offset = 35
            self.label(title,x+offset,y+(h-font.get_height())//2,color,font,width=w-offset-5)

    def link(self, title, page, x, y, w):
        self.button(title,x,y,w,partial(self.open,page))

    def toggle(self):
        if not self.full:
            self.window_size = self.window.get_size()
        self.full = not self.full
        size = self.fullscreen_size if self.full else self.window_size
        self.window = pg.display.set_mode(size, pg.FULLSCREEN if self.full else pg.RESIZABLE)

    def viewport(self):
        return pg.Rect(0,0,WIDTH,HEIGHT).fit(self.window.get_rect())

    def logical(self, position):
        view = self.viewport()
        if view.collidepoint(position):
            return ((position[0]-view.x)*WIDTH//view.w, (position[1]-view.y)*HEIGHT//view.h)
        return -1,-1

    def activate(self, index):
        if 0 <= index < len(self.controls):
            _, action, field, _ = self.controls[index]
            self.focus, self.field, self.replace = index, field, bool(field)
            if action is not None:
                action()

    def edit(self, text, erase=False):
        if self.field is None:
            return
        value = self.amount if self.field == "quantity" else self.names[self.field-1]
        if self.replace:
            value = ""
        value = value[:-1] if erase else value + text
        self.replace = False
        if self.field == "quantity":
            self.amount = value[:40]
        else:
            self.names[self.field-1] = value[:18]

    def handle(self, event):
        if event.type == pg.QUIT:
            self.running = False
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            if getattr(event,"clicks",1) > 1:
                return
            for i,(rect, *_) in enumerate(self.controls):
                if rect.collidepoint(self.logical(event.pos)):
                    self.activate(i)
                    break
        elif event.type == pg.WINDOWFOCUSLOST:
            self.held.clear()
        elif event.type == pg.KEYUP:
            self.held.discard(event.key)
        elif event.type == pg.TEXTINPUT:
            if game.displayable_text(event.text):
                self.edit(event.text)
        elif event.type == pg.KEYDOWN:
            key = event.key
            if key in self.held:
                return
            self.held.add(key)
            if key == pg.K_F11:
                self.toggle()
            elif key == pg.K_TAB:
                step = -1 if event.mod & pg.KMOD_SHIFT else 1
                self.focus = (self.focus + step) % len(self.controls)
                self.field = self.controls[self.focus][2]
                self.replace = True
            elif key in (pg.K_RETURN, pg.K_KP_ENTER):
                self.activate(self.focus)
            elif key == pg.K_BACKSPACE:
                self.edit("", True)
            elif key == pg.K_ESCAPE:
                self.back()
            elif self.page == "map" and key in (pg.K_LEFT,pg.K_RIGHT):
                index = game.TOWNS.index(self.dest) + (1 if key == pg.K_RIGHT else -1)
                self.select_destination(game.TOWNS[index % len(game.TOWNS)])

    def back(self):
        if self.page in ("help","scores","setup"):
            self.open("title")
        elif self.page in ("map","market","bank","cart","news","achievements","finish"):
            self.open("town")
        elif self.page == "journey":
            self.open("arrival")
        elif self.page in ("receipt","arrival"):
            self.advance()
        elif self.page == "results":
            self.open("title")

    def run(self):
        clock = pg.time.Clock()
        while self.running:
            self.elapsed += clock.tick(60)/1000
            if self.page == "journey" and self.elapsed >= self.duration:
                self.open("arrival")
            self.draw()
            for event in pg.event.get():
                self.handle(event)
                if event.type in (pg.KEYDOWN,pg.MOUSEBUTTONDOWN):
                    self.draw()  # Replace old hit targets immediately after navigation.
            self.present()
        pg.quit()

    def point(self,x,y):
        """Translate logical layout units to pixels inside the letterboxed viewport."""
        return round(x*self.scale),round(y*self.scale)

    def pixels(self,rect):
        r = pg.Rect(rect)
        x,y = self.point(r.x,r.y)
        right,bottom = self.point(r.right,r.bottom)
        return pg.Rect(x,y,max(1,right-x),max(1,bottom-y))

    def box(self,color,rect,width=0,border_radius=0):
        pg.draw.rect(self.canvas,color,self.pixels(rect),max(1,round(width*self.scale)) if width else 0,
                     border_radius=round(border_radius*self.scale))

    def line(self,color,start,end,width=1):
        pg.draw.line(self.canvas,color,self.point(*start),self.point(*end),max(1,round(width*self.scale)))

    def stamp(self,source,rect,cover=False,focus=0.5):
        """Make each size directly from its original source and reuse it on subsequent frames."""
        dest = self.pixels(rect)
        mode = "cover" if cover else "fit"
        key = (source,source.get_size(),dest.size,mode,focus)
        if key not in self.art_cache:
            if cover:
                self.art_cache[key] = alpine.cover(source,dest.size,focus)
            else:
                size = source.get_rect().fit(dest).size
                crisp = source.get_width() <= 24 and size[0] > source.get_width()
                self.art_cache[key] = alpine.resample(source,size,crisp=crisp)
        image = self.art_cache[key]
        self.canvas.blit(image,image.get_rect(center=dest.center))

    def picture(self,town,rect,focus=0.5):
        self.stamp(self.scenes[game.TOWNS.index(town)],rect,True,focus)

    def present(self):
        pg.display.flip()

    def draw(self):
        self.controls.clear()
        view = self.viewport()
        if view.size != self.last_size:
            self.art_cache.clear()
            self.font_cache.clear()
            self.last_size = view.size
        self.window.fill("#102B4C")
        self.canvas = self.window.subsurface(view)
        self.scale = view.w / WIDTH
        self.canvas.fill(BACKGROUND)
        self.box("#78B5DF",(0,0,640,37))
        if self.players and self.page not in ("title","scores","setup","help","results"):
            p = self.player
            self.label(p["name"],12,2,ACCENT,self.heading_small,width=182)
            self.label(p["town"]+"  /  "+p["mode"],12,19)
            for x,title,value in [(203,"DAY",f"{p['day']}/{game.MODES[p['mode']]['days']}"),
                                  (280,"COINS",p["coins"]),(359,"CARGO",f"{sum(p['cargo'].values())}/{p['capacity']}"),
                                  (447,"DEBT",game.debt(p))]:
                self.label(title,x,0,SECONDARY)
                self.label(value,x,15,INK,self.heading_small)
        else:
            self.label("SILK ROAD TRADER",12,9,ACCENT,self.heading_small)
        self.line(EDGE,(0,37),(640,37))
        getattr(self,"draw_"+self.page)()
        self.button("Window" if self.full else "Fullscreen",542,7,90,self.toggle)
        if self.notice:
            self.label(self.notice,12,338,ACCENT,width=616)

    def draw_title(self):
        self.picture("Naryn",(228,38,412,322))
        self.stamp(self.emblem,(17,61,72,26))
        self.label("Silk Road",15,94,INK,self.big)
        self.label("Trader",15,130,INK,self.big)
        self.label("Visit all six towns twice",17,183,SECONDARY)
        self.label("to keep your full fortune.",17,198,SECONDARY)
        for i,(title,page) in enumerate([("New Game","setup"),("How to Play","help"),("High Scores","scores")]):
            self.link(title,page,16,226+29*i,193)
        self.button("Exit",16,313,193,partial(setattr,self,"running",False))

    def draw_help(self):
        self.label("How to play",18,54,ACCENT,self.heading)
        self.lines("Buy where goods are cheap. Sell in another town for a profit.\nOpen Market to trade. Type a quantity or use - and +.\nSelect a map stop to see its fare. Travel confirms the trip.\nFirst visit free. Budget 100 coins per return; two returns per town.\nTrade on the last day. Arriving later ends your journey.\nVisit all towns twice for full fortune. Otherwise keep half of positive net assets.\nTwo merchants switch after completed actions or End Turn.\nTab / Shift+Tab: focus    Enter: activate    Esc: back\nLeft / Right: select map stop    F11: fullscreen",18,96)
        self.link("Back","title",18,298,92)

    def draw_setup(self):
        self.label("Prepare your caravan",18,48,ACCENT,self.heading)
        for i in (1,2):
            self.button(f"{i} merchant" + ("s" if i==2 else ""),18+(i-1)*148,86,138,
                        partial(setattr,self,"count",i),selected=self.count==i)
        for i in range(self.count):
            x = 18+300*i
            self.label(f"Merchant {i+1} name",x,122,SECONDARY)
            self.button(self.names[i] or "Enter name",x,141,260,lambda:None,field=i+1)
        self.label("Difficulty",18,185,SECONDARY)
        for i,(mode,settings) in enumerate(game.MODES.items()):
            x = 18+i*204
            self.button(mode,x,204,190,partial(setattr,self,"mode",mode),selected=self.mode==mode)
            self.label(f"{settings['coins']} coins / {settings['days']} days",x,235)
            self.label(f"Bandits {settings['bandits']}% / Storm {settings['storm']}%",x,251)
        self.button("Begin journey",18,295,148,self.start)
        self.link("Back","title",180,295,90)

    def start(self):
        if not all(game.valid_name(n) for n in self.names[:self.count]):
            self.notice = "Enter a name for each merchant."
            return
        self.players = [rules.new_merchant(n.strip(),self.mode) for n in self.names[:self.count]]
        self.active = 0
        self.open("town")

    def draw_town(self):
        p = self.player
        self.picture(p["town"],(157,38,483,322))
        self.box("#AED7F1",(0,38,156,322))
        self.stamp(self.emblem,(12,44,72,26))
        self.label(p["town"],12,71,INK,self.heading,width=140)
        entries = [("Market","market"),("Travel","map"),("Bank","bank"),("Cart","cart"),
                   ("Market News","news"),("Achievements","achievements"),("End Turn",None),("Finish Journey","finish")]
        for i,(title,page) in enumerate(entries):
            callback = partial(self.open,page) if page else partial(self.receipt,"Turn ended.")
            self.button(title,10,104+i*30,136,callback,h=25)

    def quantity(self,x,y):
        self.button("-",x,y,30,partial(self.step,-1))
        self.button(self.amount or "Type amount",x+36,y,108,lambda:None,field="quantity")
        self.button("+",x+150,y,30,partial(self.step,1))

    def step(self,change):
        try:
            number = game.ask_number(self.amount)
        except ValueError:
            number = 0
        self.amount = str(max(0,number+change))

    def draw_market(self):
        p = self.player
        self.box("#AED7F1",(337,82,290,189),border_radius=6)
        self.label("Market stall",16,48,ACCENT,self.heading)
        self.label("Good",16,91,SECONDARY)
        self.label("Unit price",182,91,SECONDARY)
        self.label("Owned",278,91,SECONDARY)
        for i,item in enumerate(game.GOODS):
            self.button(item.title(),16,112+i*35,134,partial(setattr,self,"item",item),selected=self.item==item)
            self.label(p["prices"][item],182,116+i*35)
            self.label(p["cargo"][item],278,116+i*35)
            self.stamp(self.icons[item],(157,118+i*35,16,12))
            self.line(EDGE,(16,140+i*35),(316,140+i*35))
        self.label(f"{self.item.title()} / Quantity",350,93,ACCENT)
        self.quantity(350,117)
        price = p["prices"][self.item]
        try:
            amount = game.ask_number(self.amount)
            self.label(f"{price} x {amount} = {price*amount} coins",350,161,width=275)
        except ValueError:
            self.label("Enter a whole quantity of 0 or more.",350,161)
        self.button("Buy",350,201,84,partial(self.trade,True))
        self.button("Sell",444,201,86,partial(self.trade,False))
        self.label(f"Space remaining: {p['capacity'] - sum(p['cargo'].values())} items",350,245,SECONDARY)
        self.link("Back to town","town",16,297,140)

    def trade(self,buying):
        try:
            amount = game.ask_number(self.amount)
            success, message = rules.exchange(self.player,self.item,amount,buying)
        except ValueError as error:
            self.notice = str(error)
            return
        if success:
            self.receipt(message)
        else:
            self.notice = message

    def draw_bank(self):
        p = self.player
        self.box("#AED7F1",(8,157,620,24),border_radius=3)
        self.line(EDGE,(10,208),(628,208))
        self.label("Caravan bank",16,48,ACCENT,self.heading)
        self.label("Borrow up to 200 principal. Each loan adds 10% interest, rounded up.",16,86)
        self.button("Borrow",16,111,90,partial(setattr,self,"borrow",True),selected=self.borrow)
        self.button("Repay",114,111,90,partial(setattr,self,"borrow",False),selected=not self.borrow)
        self.quantity(248,111)
        for x,title in zip((16,125,215,320,425),("Balance","Cash","Principal","Interest","Total debt")):
            self.label(title,x,164,SECONDARY)
        def row(title,data,y):
            for x,value in zip((16,125,215,320,425),(title,data["coins"],data["principal"],data["interest"],game.debt(data))):
                self.label(value,x,y)
        row("Now",p,187)
        try:
            quote = rules.loan_quote(p,game.ask_number(self.amount),self.borrow)
            row("After",quote,211)
        except ValueError as error:
            self.label(str(error),16,211,ACCENT)
        self.button("Confirm transaction",16,273,175,self.bank)
        self.link("Cancel","town",208,273,90)

    def bank(self):
        try:
            quote = rules.loan_quote(self.player,game.ask_number(self.amount),self.borrow)
        except ValueError as error:
            self.notice = str(error)
            return
        self.player.update(quote)
        self.receipt(f"{'Borrowed' if self.borrow else 'Repaid'} {self.amount} coins. Total due: {game.debt(quote)}.")

    def draw_cart(self):
        self.label("Outfitter",16,54,ACCENT,self.heading)
        self.lines("A bigger cart carries 35 items. Price: 200 coins.\nThis upgrade lasts for this merchant's entire journey.",16,107)
        self.button("Buy cart / 200 coins",16,203,180,self.cart)
        self.link("Cancel","town",210,203,90)

    def cart(self):
        p = self.player
        if p["capacity"] == 35:
            self.notice = "You already own the larger cart."
        elif p["coins"] < 200:
            self.notice = "You need 200 coins to upgrade."
        else:
            p["coins"] -= 200
            p["capacity"] = 35
            self.receipt("Paid 200 coins. Your cart now holds 35 items.")

    def draw_news(self):
        self.label("Market news",16,54,ACCENT,self.heading)
        self.lines(self.story,16,106)
        self.link("Back to town","town",16,265,140)

    def draw_achievements(self):
        self.label("Achievements",16,54,ACCENT,self.heading)
        for i,(name,condition) in enumerate(game.ACHIEVEMENTS.items()):
            done = name in self.player["achievements"]
            y = 109+i*67
            progress = f"{len(self.player['visited'])}/6 towns" if i else f"{int(done)}/1 profitable sale"
            self.label(f"{name}  /  {'Earned' if done else progress}",16,y,SECONDARY)
            self.label(condition,16,y+20)
        self.label("Full fortune requires a second visit to each town.",16,247,SECONDARY)
        self.link("Back to town","town",16,275,140)

    def map_scene(self, moving=False, top=73, height=140):
        """Draw the original landscape, sprites, labels and traveller at display size."""
        self.stamp(self.terrain,(0,top,640,height),cover=True)
        oy = top + (height-140)//2  # A taller crop keeps the road centred on the same scenery.
        points = [self.point(x,y+oy) for x,y in art.ROAD]
        for color,width in [("#694B38",6),("#E9C99B",4)]:
            pg.draw.lines(self.canvas,color,False,points,max(1,round(width*self.scale)))
        for i,town in enumerate(game.TOWNS):
            x,y = art.STOPS[i]
            y += oy
            tile = pg.Rect(x-27,y-41,54,39)
            here = town == self.player["town"] and not moving
            selected = town == self.dest
            tag = town + (" · Here" if here else "")
            label_width = self.font.size(tag)[0]+10
            plate = pg.Rect(x-label_width//2,y-59,label_width,16)
            self.stamp(self.markers[i],tile)
            if not moving:
                hit = tile.union(plate)
                index = len(self.controls)
                self.controls.append((hit,partial(self.select_destination,town),None,town))
                if index == self.focus or selected:
                    self.box(INK,tile.inflate(4,4),1,border_radius=4)
                    self.box("#F1FAFF",tile.inflate(2,2),1,border_radius=4)
            self.box(alpine.BLUE if selected else BACKGROUND,plate,border_radius=3)
            self.label(tag,plate.x+5,plate.y,"white" if selected else INK)
        if moving:
            pos = art.road_position(self.origin,self.target,min(1,self.elapsed/self.duration))
        else:
            pos = art.STOPS[game.TOWNS.index(self.player["town"])]
        phase = int(self.elapsed*4)%2 if moving else 0
        facing_left = moving and self.target < self.origin
        self.stamp(self.walkers[facing_left][phase],(round(pos[0])-23,round(pos[1])+oy-21,46,29))

    def select_destination(self,town):
        self.dest = town
        self.notice = ""

    def manifest(self, top=239):
        """Display the travelling merchant's inventory, including empty slots."""
        p = self.player
        self.box(PANEL,(395,top,235,86),border_radius=4)
        self.label("CARGO",406,top+5,ACCENT,self.heading_small)
        self.label(f"{sum(p['cargo'].values())} / {p['capacity']}",568,top+5,ACCENT,self.heading_small)
        for i,item in enumerate(game.GOODS):
            x,y = 408+(i%2)*111,top+30+(i//2)*25
            self.stamp(self.icons[item],(x,y+3,16,12))
            self.label(f"{item.title()}   {p['cargo'][item]}",x+20,y)

    def objective(self, top=213):
        p = self.player
        self.label(f"Towns visited twice: {6-len(rules.missing_towns(p))} / 6",392,48,ACCENT,self.heading_small)
        self.box(PANEL,(0,top,640,20))
        for i,town in enumerate(game.TOWNS):
            count = min(2,p["visits"][town])
            self.label(f"{town} {count}/2",7+i*105,top+2,ACCENT if count==2 else INK)

    def draw_map(self):
        self.label("Route map",14,40,ACCENT,self.heading)
        self.map_scene()
        self.objective()
        self.manifest()
        p = self.player
        fee, _, reason = rules.passage(p,self.dest)
        current = self.dest == p["town"]
        if current:
            summary = f"You are in {self.dest}. Select another town to travel."
        else:
            days = game.travel_days(p["town"],self.dest)
            summary = f"{p['town']} → {self.dest} · {days} day{'s' if days != 1 else ''}"
        self.label(summary,14,244,INK,self.heading_small)
        caption = "Travel"
        if not current and p["visits"][self.dest] in (1,2):
            caption = f"Travel · {fee} coins"
        if reason and not current:
            explanation = "Insufficient coins for this return." if p["coins"] < fee and p["visits"][self.dest] < 3 else reason
            self.label(explanation,14,269,INK)
        self.button(caption,14,303,142,self.depart,disabled=bool(reason))
        self.link("Cancel","town",166,303,90)

    def depart(self):
        if self.page != "map":
            return
        start = self.player["town"]
        ok, message = rules.travel(self.player,self.dest)
        if not ok:
            self.notice = message
            return
        self.origin, self.target = game.TOWNS.index(start), game.TOWNS.index(self.dest)
        self.duration = 1.5 + abs(self.target-self.origin)*0.35
        self.elapsed, self.story = 0, message
        self.open("journey")
        if self.player["day"] > game.MODES[self.mode]["days"]:
            self.story += "\nDay limit exceeded. This journey has ended."
            status = "Journey incomplete" if rules.missing_towns(self.player) else "Full fortune qualified"
            self.story += f"\n{status}. Final fortune: {rules.score(self.player)}."
            self.save()

    def draw_journey(self):
        self.label("On the road",14,40,ACCENT,self.heading)
        self.map_scene(True,70,180)
        self.objective(250)
        self.manifest(272)
        self.label(f"{game.TOWNS[self.origin]} → {game.TOWNS[self.target]}",14,278,INK,self.heading_small)
        self.link("Skip animation","arrival",14,312,148)

    def draw_arrival(self):
        # The event badge distinguishes each road outcome even without colour.
        event = next((s for s in self.story.splitlines() if s.startswith("Road event:")), "")
        badge = next((label for word,label in [("Bandits","!  BANDITS"),("storm","*  STORM"),
                      ("traveller","+  REWARD"),("caravan","+  GUIDE"),("ferry","~  FERRY")]
                      if word in event), "=  QUIET ROAD")
        self.label(f"{game.TOWNS[self.origin]} to {self.player['town']}",16,38,ACCENT,self.heading)
        self.label(badge,624-self.font.size(badge)[0],48,SECONDARY)
        story = [line for text in self.story.splitlines() for line in textwrap.wrap(text,58) or [""]]
        # The picture fills about 60% of the screen and only shrinks for unusually long reports.
        bottom = 270 - 15*max(0,len(story)-5)
        self.picture(self.player["town"],(0,72,640,bottom-72),focus=0.55)
        for i,line in enumerate(story):
            self.label(line,16,bottom+6+i*15)
        self.button(self.next_label(),399,326,225,self.advance)

    def receipt(self,text):
        self.story = text
        self.open("receipt")

    def draw_receipt(self):
        self.label("Merchant's ledger",16,54,ACCENT,self.heading)
        self.lines(self.story,16,110)
        self.button(self.next_label(),16,270,225,self.advance)

    def next_label(self):
        if all(p["finished"] for p in self.players):
            return "View results"
        other = self.players[(self.active+1)%len(self.players)]
        if len(self.players)==2 and not other["finished"]:
            return "Pass to " + other["name"]
        return "Continue journey"

    def advance(self):
        if all(p["finished"] for p in self.players):
            self.result_index = 0
            failures = []
            for player in self.players:
                if not player["score_saved"] and rules.finish(player):
                    failures.append(player["name"])
            self.open("results")
            if failures:
                self.notice = ("Could not save score for " + ", ".join(failures)
                               + ". " + self.notice).strip()
            return
        other = (self.active+1)%len(self.players)
        if not self.players[other]["finished"]:
            self.active = other
        self.open("town")

    def draw_finish(self):
        self.label("Finish this journey?",16,54,ACCENT,self.heading)
        self.score_summary(self.player,16,110)
        self.button("Finish Journey",16,251,150,self.finish)
        self.link("Keep playing","town",180,251,135)

    def score_summary(self,p,x,y):
        missing = rules.missing_towns(p)
        base, final = game.final_score(p), rules.score(p)
        self.label("Journey incomplete" if missing else "Full fortune qualified",x,y,ACCENT,self.heading_small)
        self.label("Still needed: "+(", ".join(missing) or "None"),x,y+19)
        self.label(f"Base fortune {base}   −   deduction {base-final}",x,y+39)
        self.label(f"Final fortune: {final}",x,y+57,ACCENT,self.heading)

    def save(self):
        error = rules.finish(self.player)
        if error:
            self.story += "\n"+error

    def finish(self):
        self.receipt(f"{self.player['name']} finished with {rules.score(self.player)} coins.")
        self.save()

    def leaderboard(self,x,y):
        self.label("Top five merchants",x,y,ACCENT)
        for i,(score,name,mode) in enumerate(self.scores):
            self.label(f"{i+1}. {name}",x,y+25+i*23,width=112)
            self.label(f"{mode}  {score}",x+116,y+25+i*23,width=116)
        if not self.scores:
            self.label("No scores available.",x,y+25)

    def draw_scores(self):
        self.leaderboard(18,78)
        self.link("Back","title",18,281,90)

    def draw_results(self):
        p = self.players[self.result_index]
        self.label("Journey ledger",16,43,ACCENT,self.heading)
        if len(self.players)==2:
            a,b = self.players
            winner = max(self.players,key=rules.score)
            outcome = "Tie" if rules.score(a)==rules.score(b) else "Winner: "+winner["name"]
            self.label(f"{a['name']} {rules.score(a)}  /  {b['name']} {rules.score(b)}  /  {outcome}",16,74,width=607)
        self.label(f"{p['name']} / {p['town']} / {p['mode']}",16,100,SECONDARY)
        cargo = 0
        for i,item in enumerate(game.GOODS):
            qty,price = p["cargo"][item],p["prices"][item]
            cargo += qty*price
            self.label(f"{item:<8}{qty:>2} x {price:<3} = {qty*price}",16,124+i*16)
        self.label(f"Cash {p['coins']} + cargo {cargo} - debt {game.debt(p)}",16,199)
        self.score_summary(p,16,214)
        self.label("Earned: "+(", ".join(p["achievements"]) or "None"),370,252,width=263)
        self.label(f"Principal {p['principal']} / Interest {p['interest']}",370,276)
        self.leaderboard(380,102)
        self.link("Title screen","title",16,324,135)
        if len(self.players)==2:
            self.button("Other merchant",166,324,145,partial(setattr,self,"result_index",1-self.result_index))


if __name__ == "__main__":
    try:
        Game().run()
    except FileNotFoundError as error:
        pg.quit()
        raise SystemExit(f"Missing game resource: {error}")
