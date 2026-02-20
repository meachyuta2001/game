import pygame
import random
import math
import os
import numpy as np

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Endless Runner V2")

clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)

LANES = [250, 400, 550]
GROUND_Y = 500
HS_FILE = "highscore.txt"

GRAVITY = 0.6
JUMP_VEL = -12

# ---------------- SOUND ----------------
def tone(freq, duration=0.1, volume=0.5):
    sample_rate = 44100
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    wave = np.sin(2 * np.pi * freq * t)
    audio = (wave * 32767 * volume).astype(np.int16)
    stereo = np.column_stack((audio, audio))
    return pygame.sndarray.make_sound(stereo)

jump_snd = tone(700,0.08)
coin_snd = tone(1200,0.05)
crash_snd = tone(200,0.2)

# -------------- HIGHSCORE --------------
def load_highscore():
    if not os.path.exists(HS_FILE):
        return 0
    try:
        with open(HS_FILE,"r") as f:
            data = f.read().strip()
            if data == "":
                return 0
            return int(data)
    except:
        return 0

def save_highscore(score):
    with open(HS_FILE,"w") as f:
        f.write(str(score))

# -------------- PLAYER -----------------
class Player:
    def __init__(self):
        self.lane = 1
        self.x = LANES[self.lane]
        self.y = GROUND_Y
        self.vel_y = 0
        self.width = 50
        self.height = 80
        self.sliding = False
        self.slide_timer = 0
        self.combo = 0

    def move_left(self):
        if self.lane > 0:
            self.lane -= 1

    def move_right(self):
        if self.lane < 2:
            self.lane += 1

    def jump(self):
        if self.y >= GROUND_Y:
            self.vel_y = JUMP_VEL
            jump_snd.play()

    def slide(self):
        if self.y >= GROUND_Y and not self.sliding:
            self.sliding = True
            self.slide_timer = 25

    def update(self):
        # smooth lane switching
        target_x = LANES[self.lane]
        self.x += (target_x - self.x) * 0.25

        # gravity jump physics
        self.vel_y += GRAVITY
        self.y += self.vel_y

        if self.y >= GROUND_Y:
            self.y = GROUND_Y
            self.vel_y = 0

        if self.sliding:
            self.slide_timer -= 1
            if self.slide_timer <= 0:
                self.sliding = False

    def rect(self):
        if self.sliding:
            return pygame.Rect(self.x-25, self.y-40, self.width, 40)
        return pygame.Rect(self.x-25, self.y-80, self.width, self.height)

    def draw(self, surf):
        if self.sliding:
            pygame.draw.rect(surf,(50,200,50),(self.x-25,self.y-40,50,40))
        else:
            pygame.draw.rect(surf,(50,200,50),(self.x-25,self.y-80,50,80))

# -------------- OBSTACLE --------------
class Obstacle:
    def __init__(self, speed):
        self.lane = random.randint(0,2)
        self.x = LANES[self.lane]
        self.y = -100
        self.speed = speed
        self.type = random.choice(["jump","slide","block"])

    def update(self):
        self.y += self.speed

    def rect(self):
        if self.type=="jump":
            return pygame.Rect(self.x-25,self.y-40,50,40)
        if self.type=="slide":
            return pygame.Rect(self.x-25,self.y-80,50,80)
        return pygame.Rect(self.x-30,self.y-80,60,80)

    def draw(self,surf):
        color = (200,50,50)
        if self.type=="slide": color=(200,100,50)
        if self.type=="block": color=(200,0,200)
        pygame.draw.rect(surf,color,self.rect())

# -------------- COIN ------------------
class Coin:
    def __init__(self,speed):
        self.lane=random.randint(0,2)
        self.x=LANES[self.lane]
        self.y=-50
        self.speed=speed
        self.frame=0

    def update(self):
        self.y+=self.speed
        self.frame+=0.2

    def rect(self):
        return pygame.Rect(self.x-15,self.y-15,30,30)

    def draw(self,surf):
        r=15+int(math.sin(self.frame)*3)
        pygame.draw.circle(surf,(255,220,0),(int(self.x),int(self.y)),r)

# -------------- GAME ------------------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.player=Player()
        self.obstacles=[]
        self.coins=[]
        self.spawn_timer=0
        self.coin_timer=0
        self.speed=6
        self.score=0
        self.high=load_highscore()
        self.shake=0
        self.state="menu"

    def spawn(self):
        self.spawn_timer+=1
        self.coin_timer+=1

        if self.spawn_timer>40:
            self.obstacles.append(Obstacle(self.speed))
            self.spawn_timer=0

        if self.coin_timer>25:
            self.coins.append(Coin(self.speed))
            self.coin_timer=0

    def update(self):
        if self.state!="play":
            return

        self.player.update()
        self.spawn()

        for o in self.obstacles:
            o.update()

        for c in self.coins:
            c.update()

        self.obstacles=[o for o in self.obstacles if o.y<HEIGHT+100]
        self.coins=[c for c in self.coins if c.y<HEIGHT+50]

        # collision
        pr=self.player.rect()

        for o in self.obstacles:
            if pr.colliderect(o.rect()):
                crash_snd.play()
                self.shake=20
                self.state="gameover"
                if self.score>self.high:
                    save_highscore(self.score)
                return

        for c in self.coins[:]:
            if pr.colliderect(c.rect()):
                coin_snd.play()
                self.score+=10+(self.player.combo*2)
                self.player.combo+=1
                self.coins.remove(c)

        self.score+=0.05
        self.speed+=0.0005

        if self.shake>0:
            self.shake-=1

    def draw_bg(self,surf):
        # parallax background
        pygame.draw.rect(surf,(30,30,60),(0,0,WIDTH,HEIGHT))
        pygame.draw.rect(surf,(50,50,90),(0,100,WIDTH,200))
        pygame.draw.rect(surf,(80,80,120),(0,250,WIDTH,200))
        pygame.draw.rect(surf,(60,60,60),(0,GROUND_Y,WIDTH,HEIGHT-GROUND_Y))

    def draw(self,surf):
        offset=(random.randint(-5,5),random.randint(-5,5)) if self.shake>0 else (0,0)
        temp=pygame.Surface((WIDTH,HEIGHT))
        self.draw_bg(temp)

        for o in self.obstacles:
            o.draw(temp)
        for c in self.coins:
            c.draw(temp)

        self.player.draw(temp)

        score_text=font.render(f"Score: {int(self.score)}",True,(255,255,255))
        high_text=font.render(f"High: {self.high}",True,(255,255,255))
        temp.blit(score_text,(10,10))
        temp.blit(high_text,(10,40))

        surf.blit(temp,offset)

        if self.state=="menu":
            self.center_text(surf,"ENDLESS RUNNER",250,40)
            self.center_text(surf,"Press SPACE to Start",320,24)

        if self.state=="gameover":
            self.center_text(surf,"GAME OVER",260,40)
            self.center_text(surf,"Press SPACE to Restart",320,24)

    def center_text(self,surf,text,y,size):
        f=pygame.font.SysFont("arial",size,True)
        t=f.render(text,True,(255,255,255))
        surf.blit(t,(WIDTH//2-t.get_width()//2,y))

# -------------- MAIN LOOP ------------
game=Game()
running=True

while running:
    clock.tick(60)

    for e in pygame.event.get():
        if e.type==pygame.QUIT:
            running=False

        if e.type==pygame.KEYDOWN:
            if game.state=="menu" and e.key==pygame.K_SPACE:
                game.state="play"
            elif game.state=="gameover" and e.key==pygame.K_SPACE:
                game.reset()
                game.state="play"
            elif game.state=="play":
                if e.key==pygame.K_LEFT:
                    game.player.move_left()
                if e.key==pygame.K_RIGHT:
                    game.player.move_right()
                if e.key==pygame.K_UP:
                    game.player.jump()
                if e.key==pygame.K_DOWN:
                    game.player.slide()

    game.update()
    game.draw(screen)
    pygame.display.flip()

pygame.quit()