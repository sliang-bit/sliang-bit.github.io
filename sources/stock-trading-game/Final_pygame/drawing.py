"""Drawing helpers on top of pygame-ce.

Every screen is laid out on a 1540 x 800 page. The Canvas scales that page to
the size of the window, so text and shapes stay sharp when the window is resized.
"""
import os

import pygame

from game_rules import MATERIALS

WIDTH,HEIGHT=1540,800

COLORS={
    'ink': (31,41,55),         # normal text
    'muted': (107,114,128),    # small captions, and prices that did not move
    'edge': (203,213,225),     # the outline of a panel
    'disabled': (229,231,235), # a button that cannot be used now
    'accent': (37,99,135),     # everything that can be clicked or needs attention
    'up': (46,158,107), 'down': (214,69,65),   # used for nothing but gains and losses
    'turn 1': (255,245,205), 'turn 2': (240,232,254),   # the panel of the player whose turn it is
    'box 1': (255,251,232), 'box 2': (246,240,255),     # the same colors, lighter, for the instructions
    'page': (232,236,241),     # the background of the instruction pages
    'signal': (217,119,6),     # the title of the home page's menu, and the signal line of the MACD chart
    'black': (0,0,0), 'white': (255,255,255), 'orange': (255,165,0),
    'gold': (191,138,0), 'silver': (112,122,138), 'bronze': (165,42,42),
}

# The first font of each list that the computer has is used
FONTS={
    'Arial': 'arial,helvetica,liberationsans,dejavusans',
    'Georgia': 'georgia,gelasio,dejavuserif',
    'Palatino': 'palatinolinotype,palatino,georgia,dejavuserif',
    'Consolas': 'consolas,menlo,dejavusansmono',
}

class Canvas:
    def __init__(self,window):
        self.images={}      # the image files at full size
        self.resize(window)

    def resize(self,window):
        """Fit the page into the window, in the middle."""
        self.window=window
        width,height=window.get_size()
        self.scale=min(width/WIDTH,height/HEIGHT)
        self.left=(width-WIDTH*self.scale)/2
        self.top=(height-HEIGHT*self.scale)/2
        self.fonts={}
        self.scaled_images={}

    def to_page(self,position):
        """Turn a position in the window into a position on the page."""
        return ((position[0]-self.left)/self.scale,(position[1]-self.top)/self.scale)

    def x(self,x):
        return round(self.left+x*self.scale)

    def y(self,y):
        return round(self.top+y*self.scale)

    def size(self,length):
        """The length in window pixels, at least 1 so that nothing disappears."""
        return max(1,round(length*self.scale))

    def area(self,rect):
        x,y,width,height=rect
        left,top=self.x(x),self.y(y)
        return pygame.Rect(left,top,max(1,self.x(x+width)-left),max(1,self.y(y+height)-top))

    def clear(self):
        self.window.fill(COLORS['white'])

    def rect(self,rect,color,opacity=100):
        area=self.area(rect)
        if opacity==100:
            self.window.fill(COLORS[color],area)
        else:
            layer=pygame.Surface(area.size)
            layer.fill(COLORS[color])
            layer.set_alpha(round(opacity*2.55))
            self.window.blit(layer,area)

    def frame(self,rect,color='black',dashes=False):
        """The outline of a rectangle, drawn just inside its edges."""
        area,width=self.area(rect),self.size(2)
        if not dashes:
            pygame.draw.rect(self.window,COLORS[color],area,width)
            return
        dash=self.size(5)
        for x in range(area.left,area.right,2*dash):
            length=min(dash,area.right-x)
            self.window.fill(COLORS[color],(x,area.top,length,width))
            self.window.fill(COLORS[color],(x,area.bottom-width,length,width))
        for y in range(area.top,area.bottom,2*dash):
            length=min(dash,area.bottom-y)
            self.window.fill(COLORS[color],(area.left,y,width,length))
            self.window.fill(COLORS[color],(area.right-width,y,width,length))

    def dashed_line(self,x1,x2,y,color):
        """A horizontal dashed line."""
        dash=self.size(5)
        for x in range(self.x(x1),self.x(x2),2*dash):
            self.window.fill(COLORS[color],(x,self.y(y),dash,self.size(1)))

    def line(self,x1,y1,x2,y2,color='black'):
        """A horizontal or vertical line, 2 wide."""
        if x1==x2:
            self.rect((x1-1,min(y1,y2),2,abs(y2-y1)),color)
        else:
            self.rect((min(x1,x2),y1-1,abs(x2-x1),2),color)

    def path(self,points,color):
        """A line through the points, 2 wide."""
        points=[(self.x(x),self.y(y)) for x,y in points]
        if len(points)>1:
            pygame.draw.lines(self.window,COLORS[color],False,points,self.size(2))

    def circle(self,x,y,radius,color,border=None):
        center=(self.x(x),self.y(y))
        if color:
            pygame.draw.aacircle(self.window,COLORS[color],center,self.size(radius))
        if border:
            pygame.draw.aacircle(self.window,COLORS[border],center,self.size(radius),self.size(2))

    def polygon(self,points,color,filled=True):
        points=[(self.x(x),self.y(y)) for x,y in points]
        pygame.draw.polygon(self.window,COLORS[color],points,0 if filled else self.size(2))

    def image(self,name,rect,opacity=100):
        area=self.area(rect)
        key=(name,area.size,opacity)
        if key not in self.scaled_images:
            if name not in self.images:
                self.images[name]=pygame.image.load(os.path.join(MATERIALS,name)).convert_alpha()
            image=pygame.transform.smoothscale(self.images[name],area.size)
            image.set_alpha(round(opacity*2.55))
            self.scaled_images[key]=image
        self.window.blit(self.scaled_images[key],area)

    def panel(self,rect,color='edge'):
        """A white card for a group of information."""
        self.rect(rect,'white',opacity=85)
        self.frame(rect,color)

    def label(self,text,x,y,size=12,color='ink',font='Arial',bold=False,align='center'):
        """Write text with its middle at (x, y), or its left end with align='left'."""
        key=(font,size,bold)
        if key not in self.fonts:
            self.fonts[key]=pygame.font.SysFont(FONTS[font],self.size(size),bold)
        text=str(text)
        face=self.fonts[key]
        image=face.render(text,True,COLORS[color])
        left=self.x(x)
        if align=='center':
            left-=image.get_width()//2
        # center the letters themselves, not the empty space around them
        letters=max(metrics[3] for metrics in face.metrics(text) if metrics)
        self.window.blit(image,(left,self.y(y)+letters//2-face.get_ascent()))
