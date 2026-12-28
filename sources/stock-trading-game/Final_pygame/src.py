"""Simulated Stock Trading Game, pygame-ce version. Run this file to play.

game_rules.py     price data, rounds and the ranking board
ai_strategies.py  the three AI opponents
indicators.py     the numbers behind the RSI and MACD charts
drawing.py        drawing helpers
src.py            the screens and the main loop (this file)
"""
import os

# Ask Windows for real pixels, so that the text stays sharp on scaled displays.
# This has to be set before pygame starts.
os.environ.setdefault('SDL_WINDOWS_DPI_AWARENESS','permonitorv2')

import pygame

import game_rules as rules
import indicators
from drawing import Canvas,HEIGHT,WIDTH

PAGE=(0,0,WIDTH,HEIGHT)
MENU_EXIT=(1370,45,60,60)
PRICE_LINES=(0.8,0.5,0.2)   # how far up the price range of the chart they are

# The keys to buy, sell and hold, for each side
KEYS=(('b','s','h'),('0','1','2'))

# The second chart, below the candlesticks
INDICATORS=('Volume','RSI','MACD')
CANDLES_BOTTOM=505
INDICATOR_TOP,INDICATOR_BOTTOM=560,690

def inside(rect,position):
    x,y,width,height=rect
    return x<=position[0]<=x+width and y<=position[1]<=y+height

def color_of(value):
    """The colors of gains and losses."""
    if value==0:
        return 'muted'
    return 'up' if value>0 else 'down'

def percent(value):
    return f'{rules.truncate(value)}%'

def draw_pointer(canvas,x,y,selected):
    """The circle beside a choice, which turns into a hand under the mouse."""
    if selected:
        canvas.image('Pointing.png',(x-30,y-20,60,40))
    else:
        canvas.circle(x,y,25,'accent')

def draw_button(canvas,rect,text,mouse,active=True):
    """A button that fills up under the mouse, or a grey one that cannot be used now."""
    x,y,width,height=rect
    if not active:
        canvas.rect(rect,'disabled')
        color='muted'
    elif inside(rect,mouse):
        canvas.rect(rect,'accent')
        color='white'
    else:
        canvas.rect(rect,'white')
        canvas.frame(rect,'accent')
        color='accent'
    canvas.label(text,x+width/2,y+height/2,24,color,bold=True)

def draw_figures(canvas,rect,figures,size):
    """A panel with a row of captions, each with its value below it."""
    canvas.panel(rect)
    x,y,width,height=rect
    step=width/len(figures)
    for i,(caption,value,color) in enumerate(figures):
        middle=x+(i+0.5)*step
        canvas.label(caption,middle,y+0.3*height,18,'muted')
        canvas.label(value,middle,y+0.65*height,size,color,bold=True)

def draw_total(canvas,x,y,trader,size):
    """The total revenue and the current status of a trader."""
    canvas.label('Total revenue',x,y,20,'muted')
    canvas.label(percent(trader.revenue),x,y+50,size,color_of(trader.revenue),bold=True)
    canvas.label('In hold' if trader.holding else 'Not in hold',x,y+105,22,
                 'accent' if trader.holding else 'muted',bold=True)

def draw_candles(canvas,game_round,left,top):
    """The candlestick chart, 680 wide, with the price lines behind the candles."""
    days=game_round.visible
    highest=max(day[2] for day in days)
    lowest=min(day[3] for day in days)
    height=CANDLES_BOTTOM-top
    pixels=height/(highest-lowest)   # per unit of money
    for share in PRICE_LINES:
        draw_level(canvas,left,top+(1-share)*height,f'{lowest+share*(highest-lowest):.2f}')
    for (x,width),day in zip(columns(left,len(days)),days):
        open_y,high_y,low_y,close_y=[top+int((highest-price)*pixels) for price in day[1:5]]
        color=color_of(day[4]-day[1])
        canvas.rect((x,min(open_y,close_y),width,abs(open_y-close_y)),color)
        canvas.line(x+width//2,high_y,x+width//2,low_y,color)

def columns(left,count):
    """The left edge and the width of each day's candle or bar."""
    interval=680/count
    return [(int(left+i*interval),int(2*interval/3)) for i in range(count)]

def draw_level(canvas,left,y,text):
    """A dashed line across a chart, with its value at the right end."""
    canvas.dashed_line(left,left+680,y,'muted')
    canvas.label(text,left+710,y,15,'muted',bold=True)

def millions(volume):
    number=volume/1000000
    decimals=2 if number<10 else 1 if number<100 else 0
    return f'{number:.{decimals}f}M'

def draw_indicator(canvas,game_round,left,name):
    """The volume, RSI or MACD chart. Its days line up with the candles above."""
    days=game_round.visible
    places=columns(left,len(days))

    def height_of(value,lowest,highest):
        share=(value-lowest)/(highest-lowest)
        return INDICATOR_BOTTOM-share*(INDICATOR_BOTTOM-INDICATOR_TOP)

    def draw_bars(values,colors,lowest,highest):
        zero=height_of(0,lowest,highest)
        for (x,width),value,color in zip(places,values,colors):
            y=height_of(value,lowest,highest)
            canvas.rect((x,min(y,zero),width,abs(y-zero)),color)

    def draw_curve(values,color,lowest,highest):
        canvas.path([(x+width//2,height_of(value,lowest,highest))
                     for (x,width),value in zip(places,values) if value is not None],color)

    def caption(text,x,color):
        canvas.label(text,left+x,INDICATOR_TOP-25,16,color,bold=True,align='left')

    if name=='Volume':
        volumes=[day[5] for day in days]
        top=max(volumes) or 1
        caption(f'Volume  {millions(volumes[-1])}',0,'ink')
        draw_level(canvas,left,INDICATOR_TOP,millions(top))
        draw_bars(volumes,[color_of(day[4]-day[1]) for day in days],0,top)
    elif name=='RSI':
        values=game_round.on_chart(game_round.rsi)
        today='not enough days yet' if values[-1] is None else f'{values[-1]:.1f}'
        caption(f'RSI ({indicators.RSI_DAYS})  {today}',0,'accent')
        for level in (70,30):
            draw_level(canvas,left,height_of(level,0,100),level)
        draw_curve(values,'accent',0,100)
    else:
        macd_days=(indicators.FAST_DAYS,indicators.SLOW_DAYS,indicators.SIGNAL_DAYS)
        line,signal,gap=[game_round.on_chart(values) for values in game_round.macd]
        # zero is always on the chart, because the bars start there
        highest,lowest=max(0,*line,*signal,*gap),min(0,*line,*signal,*gap)
        if highest==lowest:
            highest=1
        caption(f'MACD {macd_days}  {line[-1]:.3f}',0,'accent')
        caption(f'Signal  {signal[-1]:.3f}',240,'signal')
        caption(f'Difference  {gap[-1]:.3f}',390,color_of(gap[-1]))
        for value in (highest,lowest):
            draw_level(canvas,left,height_of(value,lowest,highest),f'{value:.3f}')
        canvas.dashed_line(left,left+680,height_of(0,lowest,highest),'muted')
        draw_bars(gap,[color_of(value) for value in gap],lowest,highest)
        draw_curve(line,'accent',lowest,highest)
        draw_curve(signal,'signal',lowest,highest)

class Screen:
    """One page of the game.

    buttons() lists the areas that react to a click, each with what it does.
    """
    def __init__(self,game):
        self.game=game

    def buttons(self):
        return []

    def press(self,position):
        for rect,action in self.buttons():
            if inside(rect,position):
                action()
                return

    def key(self,name):
        """Handle a key. Returns True if the key did something."""
        return False

    def drag(self,position):
        pass

    def release(self):
        pass

    def draw(self,canvas,mouse):
        raise NotImplementedError

    def go(self,screen,*args):
        """An action that opens another screen."""
        return lambda: self.game.show(screen(self.game,*args))

# ---------- Start page ----------

class StartPage(Screen):
    INFO=(1385,60,30,30)
    SETTINGS=(1330,55,40,40)
    MODES=[('One Player',375,340),('Game with an AI!',475,450),('Two Players',575,340)]
    PLACES=[('Gold',340,50,'gold'),('Silver',400,35,'silver'),('Bronze',450,30,'bronze')]

    def mode_area(self,number):
        name,y,width=self.MODES[number]
        return (280,y-25,width,50)

    def buttons(self):
        return [
            (self.mode_area(0),lambda: self.game.show(OnePlayer(self.game))),
            (self.mode_area(1),self.go(ChooseAI)),
            (self.mode_area(2),lambda: self.game.show(TwoPlayers(self.game))),
            (self.INFO,self.open_instructions),
            (self.SETTINGS,self.go(Settings)),
        ]

    def open_instructions(self):
        self.game.instructions_opened=True
        self.game.show(InstructionsMenu(self.game))

    def draw(self,canvas,mouse):
        canvas.image('background_light.jpg',PAGE)
        canvas.label('Simulated Stock Trading Game',800,110,70,font='Palatino',bold=True)
        canvas.frame((150,200,650,510))
        canvas.label('Start a Game!',475,275,60,'signal','Georgia',bold=True)
        for number,(name,y,width) in enumerate(self.MODES):
            canvas.label(name,400,y,40,font='Georgia',bold=True,align='left')
            draw_pointer(canvas,300,y,inside(self.mode_area(number),mouse))
        self.draw_ranking(canvas)

        canvas.image('Setting_icon.png',self.SETTINGS)
        canvas.label('i',1400,75,20,font='Consolas')
        canvas.circle(1400,75,15,None,border='black')
        if inside(self.SETTINGS,mouse):
            canvas.frame((1310,102,80,21))
            canvas.label('Settings',1350,112,14,bold=True)
        elif inside(self.INFO,mouse):
            canvas.frame((1350,102,100,21))
            canvas.label('Instructions',1400,112,14,bold=True)

        if not self.game.instructions_opened:
            canvas.label('Suggest reading the instructions before playing!',1375,35,12,'ink','Georgia')
            canvas.polygon([(1230,23),(1520,23),(1520,45),(1410,45),(1400,55),(1390,45),(1230,45)],
                           'ink',filled=False)
            canvas.circle(1411,64,7,'orange')

    def draw_ranking(self,canvas):
        canvas.frame((850,200,650,510))
        canvas.label('Ranking Board',1175,250,40,font='Georgia',bold=True)
        canvas.label('(Top 10 Grades for Single-Player Mode)',1175,290,20,font='Georgia')
        for i,grade in enumerate(self.game.ranking):
            result=f'{round(grade,2)}% Revenue'
            if i<3:
                name,y,size,color=self.PLACES[i]
                canvas.label(f'{name}:   {result}',1175,y,size,color,'Georgia',bold=True)
            else:
                canvas.label(f'{i+1}th place:   {result}',1175,400+30*i,25,font='Georgia')

# ---------- The game pages ----------

class GamePage(Screen):
    """What the three modes share: the background, the exit icon and the end."""
    EXIT=(30,15,60,60)
    CHART_LEFT=0
    result=None            # the screen that follows the round

    def __init__(self,game,game_round):
        super().__init__(game)
        self.round=game_round

    def keep_area(self,side):
        raise NotImplementedError

    def switch_area(self,side):
        raise NotImplementedError

    def buttons(self):
        side=self.round.turn
        holding=self.round.traders[side].holding
        return [
            (self.EXIT,self.go(StartPage)),
            (self.keep_area(side),lambda: self.choose(holding)),
            (self.switch_area(side),lambda: self.choose(not holding)),
        ]+[(area,lambda name=name: self.show_indicator(name)) for name,area in self.tabs()]

    def tabs(self):
        """The three small buttons that switch the second chart."""
        return [(name,(self.CHART_LEFT+170+120*i,716,100,36)) for i,name in enumerate(INDICATORS)]

    def show_indicator(self,name):
        self.game.indicator=name

    def key(self,name):
        """Buy, sell or hold with the keyboard. Only the keys of whose turn it is work."""
        side=self.round.turn
        if name not in KEYS[side]:
            return False
        holding=self.round.traders[side].holding
        buy,sell,hold=KEYS[side]
        if (name==buy and holding) or (name==sell and not holding):
            return False
        self.choose(holding if name==hold else not holding)
        return True

    def choose(self,hold):
        self.round.choose(hold)
        if self.round.finished:
            self.game.show(self.result(self.game,self.round))

    def draw_choices(self,canvas,side,mouse):
        holding=self.round.traders[side].holding
        active=self.round.turn==side
        buy,sell,hold=[key.upper() for key in KEYS[side]]
        draw_button(canvas,self.keep_area(side),
                    f'Keep Holding ({hold})' if holding else f'Keep Not Holding ({hold})',mouse,active)
        draw_button(canvas,self.switch_area(side),
                    f'Sell ({sell})' if holding else f'Buy ({buy})',mouse,active)

    def draw_charts(self,canvas,top,mouse):
        draw_candles(canvas,self.round,self.CHART_LEFT,top)
        draw_indicator(canvas,self.round,self.CHART_LEFT,self.game.indicator)
        for name,(x,y,width,height) in self.tabs():
            selected=name==self.game.indicator
            under_mouse=inside((x,y,width,height),mouse)
            canvas.rect((x,y,width,height),'accent' if selected else 'disabled' if under_mouse else 'white')
            canvas.frame((x,y,width,height),'accent')
            canvas.label(name,x+width/2,y+height/2,16,'white' if selected else 'accent',bold=True)

    def draw_page(self,canvas,mouse):
        canvas.image('playing_back.jpg',PAGE,opacity=10)
        canvas.image('Exit.png',self.EXIT)
        if inside(self.EXIT,mouse):
            canvas.label('Back to start page',100,45,16,align='left')

    def draw_day(self,canvas,x):
        canvas.label(f'Today is the Day {self.round.day_number}. ({self.round.days_left} days left)',
                     x,45,25,bold=True)

    def prices(self):
        today=self.round.today
        return [(name,price,'ink') for name,price in
                [('Open',today[1]),('Highest',today[2]),('Lowest',today[3]),('Close',today[4])]]

    def change_and_volume(self):
        change=self.round.change
        return [('Rate of Change',f'{change}%',color_of(change)),
                ('Volume',millions(self.round.today[5]),'ink')]

class OnePlayer(GamePage):
    CHART_LEFT=40

    def __init__(self,game):
        super().__init__(game,rules.Round(*rules.random_days(game.duration),game.chart_days,'Player'))
        self.result=OnePlayerResult

    def keep_area(self,side):
        return (835,650,310,70)

    def switch_area(self,side):
        return (1175,650,310,70)

    def draw(self,canvas,mouse):
        self.draw_page(canvas,mouse)
        self.draw_day(canvas,1160)
        canvas.panel((20,90,760,680))
        self.draw_charts(canvas,118,mouse)
        draw_figures(canvas,(800,90,720,110),self.prices(),28)
        draw_figures(canvas,(800,220,720,110),self.change_and_volume(),28)
        canvas.panel((800,350,720,420))
        draw_total(canvas,1160,410,self.round.traders[0],60)
        self.draw_choices(canvas,0,mouse)

class TwoSides(GamePage):
    """The chart in the middle and a panel for a trader on each side."""
    PANELS=((20,90,340,680),(1180,90,340,680))
    CENTERS=(190,1350)     # the middle of each panel
    TURN_COLORS=('turn 1','turn 2')
    CHART_LEFT=410

    def keep_area(self,side):
        return (self.CENTERS[side]-140,540,280,70)

    def switch_area(self,side):
        return (self.CENTERS[side]-140,640,280,70)

    def draw_market(self,canvas,mouse):
        self.draw_day(canvas,770)
        draw_figures(canvas,(380,90,780,100),self.prices()+self.change_and_volume(),22)
        canvas.panel((380,210,780,560))
        self.draw_charts(canvas,238,mouse)

    def draw_trader(self,canvas,side,note,active):
        x,trader=self.CENTERS[side],self.round.traders[side]
        canvas.panel(self.PANELS[side])
        if active:
            canvas.rect(self.PANELS[side],self.TURN_COLORS[side])
            canvas.frame(self.PANELS[side],'edge')
        canvas.label(trader.name,x,150,40,bold=True)
        canvas.label(note,x,205,20,'accent' if active else 'muted',bold=active)
        draw_total(canvas,x,300,trader,46)

class TwoPlayers(TwoSides):
    def __init__(self,game):
        super().__init__(game,rules.Round(*rules.random_days(game.duration),game.chart_days,
                                          'Player 1','Player 2'))
        self.result=TwoSidesResult

    def draw(self,canvas,mouse):
        self.draw_page(canvas,mouse)
        self.draw_market(canvas,mouse)
        for side in (0,1):
            active=self.round.turn==side
            self.draw_trader(canvas,side,"It's Your Turn!" if active else 'Hold On!',active)
            self.draw_choices(canvas,side,mouse)

class AgainstAI(TwoSides):
    def __init__(self,game,level):
        super().__init__(game,rules.AIRound(*rules.random_days(game.duration),game.chart_days,level))
        self.result=TwoSidesResult

    def draw(self,canvas,mouse):
        self.draw_page(canvas,mouse)
        self.draw_market(canvas,mouse)
        self.draw_trader(canvas,0,"It's Your Turn!",active=True)
        self.draw_choices(canvas,0,mouse)
        self.draw_trader(canvas,1,'Moves right after you',active=False)
        operation=self.round.traders[1].operation
        canvas.label('Last choice of the AI',1350,560,20,'muted')
        canvas.label(operation or 'None yet',1350,610,28,bold=True)

# ---------- The result pages ----------

class ResultPage(Screen):
    RETURN=(610,630,320,70)

    def __init__(self,game,game_round):
        super().__init__(game)
        self.round=game_round

    def buttons(self):
        return [(self.RETURN,self.go(StartPage))]

    def draw(self,canvas,mouse):
        canvas.image('Setting_back.png',PAGE,opacity=80)
        canvas.label('End of the round!',770,130,60,bold=True)
        self.draw_result(canvas)
        draw_button(canvas,self.RETURN,'Return to start page',mouse)

    def draw_revenue(self,canvas,x,trader):
        canvas.label(trader.name,x,370,35,bold=True)
        canvas.label('Total revenue',x,430,20,'muted')
        canvas.label(percent(trader.revenue),x,490,56,color_of(trader.revenue),bold=True)

class OnePlayerResult(ResultPage):
    def __init__(self,game,game_round):
        super().__init__(game,game_round)
        self.new_record=rules.add_to_ranking(game_round.traders[0].revenue)

    def draw_result(self,canvas):
        if self.new_record:
            canvas.label('Congratulations! New High Score!',770,215,36,'accent',bold=True)
        canvas.panel((520,280,500,290),'accent' if self.new_record else 'edge')
        self.draw_revenue(canvas,770,self.round.traders[0])

class TwoSidesResult(ResultPage):
    def draw_result(self,canvas):
        winner=self.round.winner()
        canvas.label(f'{winner.name} Won!' if winner else 'Tie!',770,215,36,'accent',bold=True)
        for trader,x in zip(self.round.traders,(500,1040)):
            canvas.panel((x-240,280,480,290))
            if trader is winner:
                canvas.rect((x-240,280,480,40),'accent')
                canvas.frame((x-240,280,480,290),'accent')
                canvas.label('Winner',x,300,20,'white',bold=True)
            self.draw_revenue(canvas,x,trader)

# ---------- Menus ----------

class Menu(Screen):
    """A page with the exit icon at the top right."""
    back_text='Back to Home Page'

    def back(self):
        self.game.show(StartPage(self.game))

    def buttons(self):
        return [((1300,45,200,60),self.back)]

    def draw_exit(self,canvas,mouse):
        canvas.image('Exit.png',MENU_EXIT)
        if inside(MENU_EXIT,mouse):
            width=170 if self.back_text=='Back to Home Page' else 190
            canvas.frame((1400-width/2,110,width,20))
            canvas.label(self.back_text,1400,120,14,bold=True)

class ChooseAI(Menu):
    CARDS=[
        ('Easy','AI easy.png',(185,230,400,450),
         [('Recommended for beginners',550,30),('Chases rising prices',640,20)]),
        ('Medium','AI medium.png',(570,230,400,450),
         [('Recommended for players',550,30),('with little experience',600,30),
          ('Buys dips, copies you to protect a big lead',640,18)]),
        ('Hard','AI hard.png',(955,230,400,450),
         [('Recommended for masters',550,30),('Trained model, copies you once it leads',640,18)]),
    ]

    def buttons(self):
        return super().buttons()+[(card,self.go(AgainstAI,level)) for level,_,card,_ in self.CARDS]

    def draw(self,canvas,mouse):
        canvas.image('Setting_back.png',PAGE)
        canvas.label('Please select the difficulty of AI',780,150,80,font='Georgia')
        selected=next((card for _,_,card,_ in self.CARDS if inside(card,mouse)),None)
        for level,icon,card,lines in self.CARDS:
            x=card[0]+200
            if card==selected:
                canvas.rect(card,'accent',opacity=25)
                canvas.frame(card,'accent')
                canvas.label(f'{level} AI',x,500,50,font='Georgia')
                for text,y,size in lines:
                    canvas.label(text,x,y,size,font='Georgia')
            canvas.image(icon,(x-100,250,200,200))
        self.draw_exit(canvas,mouse)

class Settings(Menu):
    HELP=(1155,205,40,40)
    RESET=(950,295,210,60)
    BAR_LEFT,BAR_WIDTH=550,750
    DURATION_Y,CHART_Y=450,600

    def __init__(self,game):
        super().__init__(game)
        self.dragging=None   # the slider that is being moved
        self.reset_text='Reset' if game.ranking else 'Empty'

    def buttons(self):
        return super().buttons()+[
            (self.HELP,self.go(SettingsInstructions)),
            (self.RESET,self.clear_ranking),
        ]

    def clear_ranking(self):
        """The first click asks for a second one, which clears the board."""
        if self.reset_text=='Reset':
            self.reset_text='Click again'
        elif self.reset_text=='Click again':
            rules.write_ranking([])
            self.reset_text='Cleared'

    def press(self,position):
        for y in (self.DURATION_Y,self.CHART_Y):
            if inside((self.BAR_LEFT-25,y-25,self.BAR_WIDTH+50,50),position):
                self.dragging=y
                self.drag(position)
                return
        super().press(position)

    def drag(self,position):
        if self.dragging is None:
            return
        share=min(max((position[0]-self.BAR_LEFT)/self.BAR_WIDTH,0),1)
        # there must always be at least one day left to trade
        if self.dragging==self.DURATION_Y:
            days=int(share*(rules.MAX_DURATION-rules.MIN_DURATION))+rules.MIN_DURATION
            self.game.duration=max(days,self.game.chart_days+1)
        else:
            days=int(share*(rules.MAX_CHART-rules.MIN_CHART))+rules.MIN_CHART
            self.game.chart_days=min(days,self.game.duration-1)

    def release(self):
        self.dragging=None

    def draw(self,canvas,mouse):
        canvas.image('Setting_back.png',PAGE,opacity=80)
        canvas.label('Settings',800,125,80,font='Georgia')
        canvas.label('Please read the instructions before customizing the settings',750,225,30,'accent')
        canvas.image('rightarrow.png',self.HELP)
        canvas.label('Reset the ranking board',750,325,30,font='Georgia')
        self.draw_reset(canvas,mouse)
        canvas.label('Duration of the Game (Days)',270,self.DURATION_Y,30,font='Georgia')
        self.draw_slider(canvas,self.DURATION_Y,self.game.duration,rules.MIN_DURATION,rules.MAX_DURATION)
        canvas.label('Days to Display on the Graph (Days)',270,self.CHART_Y,30,font='Georgia')
        self.draw_slider(canvas,self.CHART_Y,self.game.chart_days,rules.MIN_CHART,rules.MAX_CHART)
        self.draw_exit(canvas,mouse)

    def draw_reset(self,canvas,mouse):
        """Blue when there is something to clear, orange under the mouse, grey when done."""
        x,y,width,height=self.RESET
        if self.reset_text in ('Empty','Cleared'):
            fill,color='disabled','muted'
        elif self.reset_text=='Click again' or inside(self.RESET,mouse):
            fill,color='orange','ink'
        else:
            fill,color='accent','white'
        canvas.rect(self.RESET,fill)
        canvas.circle(x+34,y+height/2,20,'white')
        canvas.image('Refresh_icon.png',(x+20,y+height/2-14,28,28))
        canvas.label(self.reset_text,x+130,y+height/2,24,color,bold=True)

    def draw_slider(self,canvas,y,days,lowest,highest):
        left,width=self.BAR_LEFT,self.BAR_WIDTH
        canvas.circle(left,y,10,'black')
        canvas.circle(left+width,y,10,'black')
        canvas.rect((left,y-10,width,20),'black')
        canvas.rect((left+2,y-5,width-4,10),'white')
        canvas.circle(left+width*(days-lowest)/(highest-lowest),y,20,'accent',border='black')
        canvas.label(days,1400,y,30,font='Georgia')

# ---------- Instructions ----------

class InstructionsMenu(Menu):
    def pages(self):
        return [('Instructions for Home Page',HomePageInstructions),
                ('Instructions for One Player',OnePlayerInstructions),
                ('Instructions for Game with an AI',AIInstructions),
                ('Instructions for Two Players',TwoPlayersInstructions),
                ('Instructions for Settings',SettingsInstructions),
                ('Instructions for Charts and Keyboard',ChartInstructions)]

    def row(self,number):
        return (600,170+95*number,800,95)

    def buttons(self):
        return super().buttons()+[(self.row(i),self.go(page))
                                  for i,(_,page) in enumerate(self.pages())]

    def draw(self,canvas,mouse):
        canvas.image('Setting_back.png',PAGE,opacity=80)
        canvas.label('Instructions Menu',800,125,60,'orange','Georgia')
        selected=next((i for i in range(len(self.pages())) if inside(self.row(i),mouse)),None)
        for i,(name,_) in enumerate(self.pages()):
            canvas.label(name,600,217+95*i,40,font='Georgia',align='left')
            draw_pointer(canvas,300,217+95*i,i==selected)
        self.draw_exit(canvas,mouse)

class Instructions(Menu):
    back_text='Back to Instruction Menu'
    title=''
    title_y=100

    def back(self):
        self.game.show(InstructionsMenu(self.game))

    def draw(self,canvas,mouse):
        canvas.rect(PAGE,'page')
        canvas.label(self.title,800,self.title_y,50,font='Georgia')
        self.draw_exit(canvas,mouse)
        self.draw_details(canvas,mouse)

class TextInstructions(Instructions):
    """Two boxes, each with a picture and an explanation below it."""
    title_y=90
    pictures=()
    texts=()       # the lines of each box
    box_colors=('white','white')

    def draw_details(self,canvas,mouse):
        for left,picture,lines,color in zip((20,780),self.pictures,self.texts,self.box_colors):
            canvas.rect((left,145,740,640),color)
            canvas.frame((left,145,740,640),'edge')
            canvas.image(picture,(left+20,165,700,350))
            canvas.frame((left+20,165,700,350))
            for i,line in enumerate(lines):
                canvas.label(line,left+370,650+40*(i-(len(lines)-1)/2),20,font='Georgia')

class OnePlayerInstructions(TextInstructions):
    title='Instructions for One Player'
    pictures=('Single_Ins.png','candle.png')
    texts=(['Trade one stock, picked at random from real price history',
            "The chart is on the left, and the day's prices are at the top right",
            'Choose once a day, with the two buttons or the keys',
            'Without the stock: Buy (B) or Keep Not Holding (H)',
            'With the stock: Sell (S) or Keep Holding (H)',
            'The 10 best results go on the ranking board'],
           ['Each candlestick shows the prices of one day',
            'Green: the price closed higher than it opened. Red: it closed lower',
            'The thin line reaches the highest and the lowest price of the day',
            'Many candlesticks form a K-line diagram, which shows the trend',
            'The dashed lines mark 20%, 50% and 80% of the price range'])

class TwoPlayersInstructions(TextInstructions):
    title='Instructions for Two Players'
    pictures=('Double_Ins_1.png','Double_Ins_2.png')
    box_colors=('box 1','box 2')
    texts=(['Player 1 uses the left panel and chooses first each day',
            'Keys: B = Buy, S = Sell, H = Hold',
            'The panel is yellow when it is your turn',
            'Both players trade the same stock on the same days',
            'The higher total revenue at the end wins'],
           ['Player 2 uses the right panel and chooses second',
            'Keys: 0 = Buy, 1 = Sell, 2 = Hold',
            'The panel is purple when it is your turn',
            'The next day starts after your choice',
            'The buttons are grey when it is not your turn'])

class AIInstructions(TextInstructions):
    title='Instructions for Game with an AI'
    pictures=('AI_Ins_1.png','AI_Ins_2.png')
    texts=(['Choose a level: Easy, Medium or Hard',
            'You and the AI trade the same stock on the same days',
            'The higher total revenue at the end wins'],
           ['Use the left panel, with the buttons or the keys B, S and H',
            'You choose first each day, and the AI follows at once',
            "The right panel shows the AI's revenue and its last choice"])

class ChartInstructions(TextInstructions):
    title='Instructions for Charts and Keyboard'
    pictures=('Chart_Ins_1.png','Chart_Ins_2.png')
    texts=(['The three small buttons switch the second chart',
            'Volume: how many shares were traded',
            'RSI (14): recent gains against losses, from 0 to 100',
            'Above 70 is often called overbought, and below 30 oversold',
            'MACD (blue): the 12-day average price minus the 26-day one',
            'Signal (orange): the 9-day average of MACD. Bars: the difference'],
           ['Play with the mouse, the keyboard, or both',
            'One Player, Game with an AI and Player 1:  B = Buy, S = Sell, H = Hold',
            'Player 2:  0 = Buy, 1 = Sell, 2 = Hold',
            'Hold: keep the stock, or stay without it',
            'Only one key or button counts at a time, so release it before the next'])

class HoverInstructions(Instructions):
    """A picture with dashed boxes that explain themselves under the mouse."""
    picture=''
    frame=(0,0,0,0)
    boxes=()       # for each box: the area, the text size, the first line's y, the step, the lines

    def draw_details(self,canvas,mouse):
        canvas.image(self.picture,self.frame)
        canvas.frame(self.frame)
        for area,size,y,step,lines in self.boxes:
            selected=inside(area,mouse)
            canvas.frame(area,'orange' if selected else 'black',dashes=True)
            if selected:
                for i,line in enumerate(lines):
                    canvas.label(line,1200,y+i*step,size,font='Georgia')

class HomePageInstructions(HoverInstructions):
    title='Instructions for Home Page'
    title_y=75
    picture='Mainpage_Ins.png'
    frame=(30,250,850,450)
    boxes=(
        ((108,357,368,297),25,475,0,['Choose a game mode and click to start']),
        ((495,357,368,297),25,475,0,['The 10 best results of One Player']),
        ((752,278,70,26),25,475,0,['Open the settings or the instructions']),
    )

    def draw_details(self,canvas,mouse):
        canvas.label('Move the mouse over a dashed box to see what it does',800,125,20,font='Georgia')
        canvas.label('Example',455,200,35,font='Georgia')
        super().draw_details(canvas,mouse)

class SettingsInstructions(HoverInstructions):
    title='Instructions for Settings'
    picture='Setting_Ins.png'
    frame=(80,250,800,400)
    boxes=(
        ((255,345,450,30),25,450,0,['Click the arrow to open this page']),
        ((380,392,310,38),25,425,50,['Click twice to clear the ranking board',
                                      'The button is grey when the board is empty']),
        ((90,462,780,30),25,425,50,['Drag to set the length of a game',
                                    '20 to 100 days, for all game modes']),
        ((84,540,792,30),25,425,50,['Drag to set how many days the chart shows',
                                    '10 to 50 days, for all game modes']),
    )

    def draw_details(self,canvas,mouse):
        canvas.label('Move the mouse over a dashed box to see what it does',800,175,30,font='Georgia')
        canvas.label('Example',460,700,25,font='Georgia')
        super().draw_details(canvas,mouse)

# ---------- Main loop ----------

class Game:
    def __init__(self):
        self.duration=50      # days in a round, including those on the first chart
        self.chart_days=20    # days shown on the chart
        self.instructions_opened=False
        self.indicator=INDICATORS[0]
        self.held=None        # the key or 'mouse' that is pressed now
        self.show(StartPage(self))

    def show(self,screen):
        self.screen=screen
        self.ranking=rules.read_ranking()

    def handle(self,event,canvas):
        # while a key or the mouse button is down, no other one counts, so that
        # two presses at the same time cannot make two choices
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            if self.held is None:
                self.held='mouse'
                self.screen.press(canvas.to_page(event.pos))
        elif event.type==pygame.MOUSEBUTTONUP and event.button==1:
            if self.held=='mouse':
                self.held=None
            self.screen.release()
        elif event.type==pygame.KEYDOWN:
            # the number pad gives names like [0]
            if self.held is None and self.screen.key(pygame.key.name(event.key).strip('[]')):
                self.held=event.key
        elif event.type==pygame.KEYUP:
            if self.held==event.key:
                self.held=None
        elif event.type==pygame.WINDOWFOCUSLOST:
            self.held=None
        elif event.type==pygame.MOUSEMOTION and event.buttons[0]:
            self.screen.drag(canvas.to_page(event.pos))
        elif event.type==pygame.VIDEORESIZE:
            canvas.resize(pygame.display.get_surface())

    def draw(self,canvas,mouse):
        canvas.clear()
        self.screen.draw(canvas,mouse)

def open_window():
    """A resizable window that fits on the display."""
    width,height=pygame.display.get_desktop_sizes()[0]
    scale=min(0.95*width/WIDTH,0.88*height/HEIGHT)
    pygame.display.set_caption('Simulated Stock Trading Game')
    return pygame.display.set_mode((int(WIDTH*scale),int(HEIGHT*scale)),pygame.RESIZABLE)

def main():
    pygame.display.init()
    pygame.font.init()
    canvas=Canvas(open_window())
    pygame.key.stop_text_input()   # so that a Chinese input method does not catch the keys
    game=Game()
    clock=pygame.time.Clock()
    while True:
        # wait for something to happen, then handle everything that has happened
        for event in [pygame.event.wait()]+pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                return
            game.handle(event,canvas)
        game.draw(canvas,canvas.to_page(pygame.mouse.get_pos()))
        pygame.display.flip()
        clock.tick(60)

if __name__=='__main__':
    main()
