from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math, random, string, time

# ---------------- Window ----------------
WIN_W, WIN_H = 1000, 800
ASPECT = WIN_W / WIN_H

# ---------------- Camera ----------------
camera_pos = (0, 160, 380)
fovY = 60

# ---------------- Ground ----------------
CELL_SIZE = 55
GRID_COLS = 15
GRID_ROWS = 45
HALF_W = (GRID_COLS * CELL_SIZE) / 2
SCROLL_SPEED = 4.5
z_scroll = 0.0

# Speed progression
speed_multiplier = 1.0
speed_increase_interval = 15.0
last_speed_increase = 0.0

# ---------------- Lanes ----------------
LANE_WIDTH = 130
LANES = [-LANE_WIDTH, 0, LANE_WIDTH]

# ---------------- Player ----------------
player_lane = 1
player_x = LANES[player_lane]
player_z = 0.0
player_y = 0.0

BODY_RADIUS = 18
BODY_HEIGHT = 50
HEAD_RADIUS = 15
ARM_LENGTH = 25
LEG_LENGTH = 30

on_ground = True
vy = 0.0
GRAVITY = -1.5
JUMP_VEL = 26.0

running_animation = 0.0

# ---------------- Coins ----------------
coins = []
COIN_RADIUS = 14
SPAWN_CHANCE = 0.08
MAX_COINS = 40
coin_count = 0
coin_rotation = 0.0

# ---------------- Obstacles ----------------
obstacles = []
OBSTACLE_WIDTH = 40
OBSTACLE_HEIGHT = 50
OBSTACLE_DEPTH = 40
OBSTACLE_SPAWN_CHANCE = 0.045
MAX_OBSTACLES = 12
lives = 10
OBSTACLE_MIN_SPAWN_DIST = 1200
OBSTACLE_MAX_SPAWN_DIST = 3200

# ---------------- Memory Game ----------------
letters_to_show = []
current_letter_index = 0
letter_start_time = 0
letter_display_time = 1.8
input_phase = False
level = 1
max_level = 5
memory_done = False
correct_inputs = 0
memory_score = 0
streak_bonus = 1

# ---------------- Game State ----------------
game_state = "playing"
start_time = None

# ---------------- Text ----------------
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18, color=(1,1,1)):
    glColor3f(*color)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_large_text(x, y, text, color=(1,1,1)):
    draw_text(x, y, text, GLUT_BITMAP_HELVETICA_18, color)

# ---------------- Player ----------------
def draw_player():
    global running_animation
    glPushMatrix()
    glTranslatef(player_x, player_y, player_z)
    body_bob = math.sin(running_animation * 12) * 2.0 if on_ground else 0
    glTranslatef(0, body_bob, 0)
    
    # Torso
    glColor3f(0.2, 0.4, 0.9)
    glPushMatrix()
    glRotatef(-90, 1,0,0)
    gluCylinder(gluNewQuadric(), BODY_RADIUS, BODY_RADIUS*0.8, BODY_HEIGHT, 16,8)
    glPopMatrix()
    
    # Head approximation with cylinder (instead of glutSolidSphere)
    glColor3f(0.9,0.7,0.5)
    glPushMatrix()
    glTranslatef(0, BODY_HEIGHT + HEAD_RADIUS + 2, 0)
    glRotatef(-90,1,0,0)
    gluCylinder(gluNewQuadric(), HEAD_RADIUS, HEAD_RADIUS*0.8, HEAD_RADIUS*2, 12,6)
    glPopMatrix()
    
    # Arms
    arm_swing = math.sin(running_animation*8)*30 if on_ground else 0
    glColor3f(0.2,0.4,0.9)
    for side in [-1,1]:
        glPushMatrix()
        glTranslatef(side*BODY_RADIUS*1.2, BODY_HEIGHT*0.8, 0)
        glRotatef(side*arm_swing,1,0,0)
        glRotatef(-90,1,0,0)
        gluCylinder(gluNewQuadric(), BODY_RADIUS*0.4, BODY_RADIUS*0.3, ARM_LENGTH,8,4)
        glPopMatrix()
    
    # Legs
    leg_swing = math.sin(running_animation*10)*25 if on_ground else 0
    for side in [-1,1]:
        glColor3f(0.15,0.3,0.7)
        glPushMatrix()
        glTranslatef(side*BODY_RADIUS*0.5,0,0)
        glRotatef(-side*leg_swing,1,0,0)
        glRotatef(-90,1,0,0)
        gluCylinder(gluNewQuadric(), BODY_RADIUS*0.5, BODY_RADIUS*0.4, LEG_LENGTH,8,4)
        glPopMatrix()
    
    glPopMatrix()

# ---------------- Coins ----------------
def spawn_coin():
    lane_x = random.choice(LANES)
    z = -(random.randint(800,2200) + z_scroll)
    coin_type = random.choice(['normal','bonus','speed'])
    coins.append([lane_x, z, coin_type, random.random()*6.28])

def draw_coins_and_check():
    global coin_count, memory_score, coin_rotation
    coin_rotation += 0.1
    for c in coins[:]:
        cx, cz0, coin_type, initial_rot = c
        cz = cz0 + z_scroll
        if cz > 250:
            coins.remove(c)
            continue
        float_offset = math.sin(coin_rotation+initial_rot)*8
        glPushMatrix()
        glTranslatef(cx, COIN_RADIUS+10+float_offset, cz)
        glRotatef(coin_rotation*57.3 + initial_rot*57.3, 0,1,0)
        if coin_type=='normal': glColor3f(1,0.85,0); coin_value=1
        elif coin_type=='bonus': glColor3f(0.9,0.1,0.9); coin_value=3
        else: glColor3f(0.1,1.0,0.1); coin_value=1
        for h in range(-1,2):
            glPushMatrix()
            glTranslatef(0,h*2,0)
            glRotatef(-90,1,0,0)
            gluCylinder(gluNewQuadric(),COIN_RADIUS,COIN_RADIUS,2,12,4)
            glPopMatrix()
        glPopMatrix()
        if abs(cx-player_x)<(COIN_RADIUS*1.5 + BODY_RADIUS) and abs(cz-player_z)<(COIN_RADIUS*1.5 + BODY_RADIUS):
            coins.remove(c)
            coin_count += coin_value
            if coin_type=='bonus': memory_score +=50

# ---------------- Obstacles ----------------
def spawn_obstacle():
    lane_x = random.choice(LANES)
    z = -(random.randint(OBSTACLE_MIN_SPAWN_DIST, OBSTACLE_MAX_SPAWN_DIST) + z_scroll)
    obstacles.append([lane_x, z])

def draw_obstacles_and_check():
    global lives, game_state
    for obs in obstacles[:]:
        ox, oz0 = obs
        oz = oz0 + z_scroll
        if oz > 250:
            obstacles.remove(obs)
            continue
        glPushMatrix()
        glTranslatef(ox, OBSTACLE_HEIGHT/2, oz)
        glColor3f(0.8,0.2,0.2)
        # Use cube approximation with glBegin/glVertex
        half = OBSTACLE_WIDTH/2
        glBegin(GL_QUADS)
        # front
        glVertex3f(-half,0,half); glVertex3f(half,0,half); glVertex3f(half,OBSTACLE_HEIGHT,half); glVertex3f(-half,OBSTACLE_HEIGHT,half)
        # back
        glVertex3f(-half,0,-half); glVertex3f(half,0,-half); glVertex3f(half,OBSTACLE_HEIGHT,-half); glVertex3f(-half,OBSTACLE_HEIGHT,-half)
        # left
        glVertex3f(-half,0,-half); glVertex3f(-half,0,half); glVertex3f(-half,OBSTACLE_HEIGHT,half); glVertex3f(-half,OBSTACLE_HEIGHT,-half)
        # right
        glVertex3f(half,0,-half); glVertex3f(half,0,half); glVertex3f(half,OBSTACLE_HEIGHT,half); glVertex3f(half,OBSTACLE_HEIGHT,-half)
        # top
        glVertex3f(-half,OBSTACLE_HEIGHT,half); glVertex3f(half,OBSTACLE_HEIGHT,half); glVertex3f(half,OBSTACLE_HEIGHT,-half); glVertex3f(-half,OBSTACLE_HEIGHT,-half)
        glEnd()
        glPopMatrix()
        if abs(ox-player_x)<(BODY_RADIUS+OBSTACLE_WIDTH/2) and abs(oz-player_z)<(BODY_RADIUS+OBSTACLE_DEPTH/2) and player_y<OBSTACLE_HEIGHT:
            obstacles.remove(obs)
            lives -= 1
            if lives<=0: game_state="game_over"

# ---------------- Ground ----------------
def draw_ground_checkerboard():
    base_offset = z_scroll % CELL_SIZE
    z_start = -GRID_ROWS*CELL_SIZE + base_offset
    for r in range(GRID_ROWS+3):
        z0 = z_start + r*CELL_SIZE
        z1 = z0 + CELL_SIZE
        for c in range(GRID_COLS):
            x0 = c*CELL_SIZE - HALF_W
            x1 = x0 + CELL_SIZE
            if (r+c)%2==0: glColor3f(0.85,0.85,0.85)
            else: glColor3f(0.6,0.4,0.9)
            glBegin(GL_QUADS)
            glVertex3f(x0,0,z0)
            glVertex3f(x1,0,z0)
            glVertex3f(x1,0,z1)
            glVertex3f(x0,0,z1)
            glEnd()

# ---------------- Memory Game ----------------
def start_level(lvl):
    global letters_to_show, current_letter_index, letter_start_time, input_phase
    global memory_done, correct_inputs, streak_bonus
    num_letters = min(lvl+2,8)
    letters_to_show = [random.choice(string.ascii_uppercase) for _ in range(num_letters)]
    current_letter_index = 0
    letter_start_time = time.time()
    input_phase = False
    memory_done = False
    correct_inputs = 0
    streak_bonus = 1

def update_memory():
    global current_letter_index, letter_start_time, input_phase, memory_done
    if memory_done or game_state!="playing": return
    now = time.time()
    if current_letter_index < len(letters_to_show):
        if now - letter_start_time >= letter_display_time:
            current_letter_index += 1
            letter_start_time = now
            if current_letter_index >= len(letters_to_show):
                input_phase = True
    else:
        input_phase = True

def handle_memory_input(key_char):
    global game_state, level, memory_done, memory_score, streak_bonus, correct_inputs
    if not input_phase or memory_done or game_state!="playing": return
    if correct_inputs < len(letters_to_show):
        expected_letter = letters_to_show[correct_inputs]
        if key_char == expected_letter:
            correct_inputs += 1
            memory_score += 10*streak_bonus
            if correct_inputs >= len(letters_to_show):
                memory_done = True
                streak_bonus = min(streak_bonus+1,5)
                if level >= max_level:
                    game_state = "win"
                else:
                    level += 1
                    start_level(level)
        else:
            memory_score = max(0,memory_score-20)
            streak_bonus = 1
            correct_inputs = 0

# ---------------- Input ----------------
def keyboardListener(key,x,y):
    global vy, on_ground, start_time
    if start_time is None: start_time=time.time()
    try: key_str = key.decode('utf-8') if isinstance(key,bytes) else str(key)
    except: key_str=''
    if key_str == '8': restart_game(); return
    if game_state != "playing": handle_memory_input(key_str.upper()); return
    if key_str==' ' and on_ground: vy=JUMP_VEL
    elif len(key_str)==1: handle_memory_input(key_str.upper())

def specialKeys(key,x,y):
    global player_lane, player_x, vy, on_ground
    if game_state!="playing": return
    if key==GLUT_KEY_LEFT and player_lane>0: player_lane-=1; player_x=LANES[player_lane]
    elif key==GLUT_KEY_RIGHT and player_lane<len(LANES)-1: player_lane+=1; player_x=LANES[player_lane]
    elif key==GLUT_KEY_UP and on_ground: vy=JUMP_VEL

def restart_game():
    global player_lane, player_x, player_y, vy, on_ground
    global coins, coin_count, obstacles, lives, z_scroll
    global game_state, start_time, level, memory_score
    player_lane=1; player_x=LANES[player_lane]; player_y=0; vy=0; on_ground=True
    coins=[]; coin_count=0; obstacles=[]; lives=10; z_scroll=0
    level=1; memory_score=0; start_level(level)
    game_state="playing"; start_time=None

# ---------------- Update ----------------
# ... (all imports and previous global variables remain the same) ...

# ---------------- Update ----------------
def update():
    global z_scroll, vy, player_y, on_ground, running_animation
    global last_speed_increase, speed_multiplier, start_time

    if game_state!="playing":
        glutPostRedisplay()
        return

    now = time.time()
    if start_time and now-last_speed_increase>speed_increase_interval:
        speed_multiplier += 0.05
        last_speed_increase = now

    z_scroll += SCROLL_SPEED * speed_multiplier
    running_animation += 0.05

    vy += GRAVITY
    player_y += vy
    if player_y <= 0:
        player_y = 0
        vy = 0
        on_ground = True
    else:
        on_ground = False

    if len(coins) < MAX_COINS and random.random() < SPAWN_CHANCE:
        spawn_coin()
    if len(obstacles) < MAX_OBSTACLES and random.random() < OBSTACLE_SPAWN_CHANCE:
        spawn_obstacle()

    update_memory()

    glutPostRedisplay()

# ---------------- Idle ----------------
def idle():
    update()  # Call update continuously

# ---------------- Display ----------------
def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    
    # Fake background by drawing a big quad (instead of glClearColor)
    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluOrtho2D(-WIN_W//2, WIN_W//2, -WIN_H//2, WIN_H//2)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    glColor3f(0.5,0.8,1.0)
    glBegin(GL_QUADS)
    glVertex2f(-WIN_W//2,-WIN_H//2)
    glVertex2f(WIN_W//2,-WIN_H//2)
    glVertex2f(WIN_W//2,WIN_H//2)
    glVertex2f(-WIN_W//2,WIN_H//2)
    glEnd()

    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluPerspective(fovY, ASPECT, 1, 5000)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    gluLookAt(camera_pos[0], camera_pos[1], camera_pos[2],0,0,0,0,1,0)

    draw_ground_checkerboard()
    draw_player()
    draw_coins_and_check()
    draw_obstacles_and_check()

    draw_text(20, WIN_H-30, f"Lives: {lives}")
    draw_text(20, WIN_H-60, f"Coins: {coin_count}")
    draw_text(20, WIN_H-90, f"Memory Score: {memory_score}")
    draw_text(20, WIN_H-120, f"Level: {level}")

    if input_phase and not memory_done and correct_inputs<len(letters_to_show):
        draw_large_text(WIN_W//2-50, WIN_H-50, f"Type: {letters_to_show[correct_inputs]}")

    if game_state=="game_over":
        draw_large_text(WIN_W//2-80, WIN_H//2, "GAME OVER", (1,0,0))
        draw_large_text(WIN_W//2-100, WIN_H//2-50, "Press 8 to Restart", (1,1,0))
    elif game_state=="win":
        draw_large_text(WIN_W//2-50, WIN_H//2, "YOU WIN!", (0,1,0))

    glutSwapBuffers()

# ---------------- Init ----------------
def init():
    start_level(level)

# ---------------- Main ----------------
glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
glutInitWindowSize(WIN_W, WIN_H)
glutCreateWindow(b"Attention Game")
init()
glutDisplayFunc(display)
glutKeyboardFunc(keyboardListener)
glutSpecialFunc(specialKeys)
glutIdleFunc(idle)  
glutMainLoop()
