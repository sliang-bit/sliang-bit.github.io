"""Runs the pygame-ce version of the game inside a web page.

play.js starts this file with Pyodide, which is Python compiled for the browser.
The game itself is unchanged: this file only swaps the price data, the fonts and
the main loop, which has to give the browser a turn after every frame.
"""
import asyncio
import json
import os
import sys
import types

HERE=os.path.dirname(os.path.abspath(__file__))
# keys only reach the game after a click on it, so the page can still be scrolled
os.environ['SDL_EMSCRIPTEN_KEYBOARD_ELEMENT']='#canvas'
# pandas is only used to read the Excel files, which the web version does not have
sys.modules['pandas']=types.ModuleType('pandas')

import pygame
from js import localStorage

import game_rules as rules
import src
from drawing import Canvas,HEIGHT,WIDTH

RANKING_KEY='stock-trading-game-ranking'

with open(os.path.join(HERE,'prices.json')) as file:
    PRICES=json.load(file)
rules.load_stock=lambda number: PRICES[number-1]

# the web version uses simulated prices, so its instructions have to say so
trade_line,*other_lines=src.OnePlayerInstructions.texts[0]
src.OnePlayerInstructions.texts=(['Trade one stock, picked at random from simulated prices',*other_lines],
                                 src.OnePlayerInstructions.texts[1])

def web_font(names,size,bold=False,italic=False):
    """A browser has no system fonts to offer, so the game brings its own."""
    family='Gelasio' if 'georgia' in names else 'LiberationSans'
    style='Bold' if bold else 'Regular'
    return pygame.font.Font(os.path.join(HERE,'fonts',f'{family}-{style}.ttf'),size)

def load_ranking():
    """The ranking board stays in the visitor's own browser."""
    try:
        saved=localStorage.getItem(RANKING_KEY) or ''
        [float(line) for line in saved.split()]
    except Exception:   # storage is switched off, or holds something else
        saved=''
    with open(rules.RANKING_FILE,'w') as f:
        f.write(saved)
    return saved

def save_ranking(saved):
    with open(rules.RANKING_FILE) as f:
        ranking=f.read()
    if ranking!=saved:
        try:
            localStorage.setItem(RANKING_KEY,ranking)
        except Exception:
            pass
    return ranking

async def main(width,on_ready):
    """Play in a window this many pixels wide. The web page scales it to fit."""
    pygame.display.init()
    pygame.font.init()
    pygame.font.SysFont=web_font
    saved=load_ranking()
    canvas=Canvas(pygame.display.set_mode((width,round(width*HEIGHT/WIDTH))))
    game=src.Game()
    game.draw(canvas,(-1,-1))
    pygame.display.flip()
    on_ready()
    while True:
        events=pygame.event.get()
        for event in events:
            game.handle(event,canvas)
        if events:
            game.draw(canvas,canvas.to_page(pygame.mouse.get_pos()))
            pygame.display.flip()
            saved=save_ranking(saved)
        await asyncio.sleep(1/60)
