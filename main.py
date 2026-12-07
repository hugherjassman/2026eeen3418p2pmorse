from morselist import morse
from machine import Pin, ADC, SPI, I2C,Timer
import network
import socket
import time
from time import ticks_ms, ticks_diff
import st7789
import vga8x8
import random
import struct
import json
HighScoreFile = "highScores.json"
highScores = [0, 0, 0]  #Easy, normal, hard

#uhhh
toggle = 0
delay = 100
tick = 0
t_edge = ticks_ms()
debo_ms = 20
stay = 0
prev = 1
count = []
status = "middle"
select = "middle"
way = 0
confirm = [1, 0, 0, 0]
DiffNames = ["Easy", "Normal", "HARD"]
game_char = ""
game_options = {} 
correct_dir = ""
q_time_ms = 5000
q_start_ms = 0
last_bar_w = -1
score = 0
is_new_high = False
choicey=0
TIMER_TICK_MS = 50
game_timer = Timer(-1)
game_timer_active = False
game_time_left_ms = 0
game_timed_out = False

#wifi stuff important
SSID = "PICO_MORSE_AP"
PASSWORD = "morse1234"
PORT = 8080

pair_choice = 0 #0=Host, 1=Join
net_role = None       
wlan = None
server_sock = None
peer_sock = None
remote_count = []

CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,?"
GUIDE_ROWS = [
    "  ".join([CHARS[i] + ":" + morse[i] for i in range(0, 13)]) + "   ",
    "  ".join([CHARS[i] + ":" + morse[i] for i in range(13, 26)]) + "   ",
    "  ".join([CHARS[i] + ":" + morse[i] for i in range(26, len(CHARS))]) + "   ",
]
guide_pos= 0
last_scroll= 0

myMsg= ""
peer_msg= ""
zsk_start= 0
zsk_acted= False
ZSK_DEBO_MS= 30
ZSK_SEND_MS= 700

#stick and butt state
joy_dir= "middle"
joy_start= 0
joy_moved= False
last_repeat= 0

press_start= 0
back_start= 0
last_irq= 0
is_holding= False
held_duration= 0
press_done= False
back_locked= False
BACK_HOLD_MS= 2000

#haha... butt
butt= Pin(14, Pin.IN, Pin.PULL_UP)

# Joystick parts
xsk= ADC(26)
ysk= ADC(27)
zsk= Pin(22, Pin.IN, Pin.PULL_UP)

# MPU6050
i2c= I2C(0, scl=Pin(5), sda=Pin(4), freq=400000)
MPU_ADDR= 0x68
mpu_ready= False
mpu_neutral= True
MPU_THRESH= 9000
try:
    if MPU_ADDR in i2c.scan():
        i2c.writeto_mem(MPU_ADDR, 0x6B, b'\x00')  #should turn it on
        mpu_ready = True
except OSError:
    mpu_ready = False
def read_mpu_dir():
    global mpu_neutral
    if not mpu_ready:
        return "middle"
    try:
        raw = i2c.readfrom_mem(MPU_ADDR, 0x3B, 6) 
        ax, ay, az = struct.unpack(">hhh", raw)
    except OSError:
        return "middle"

    #reset ts
    if abs(ax) < (MPU_THRESH // 2) and abs(ay) < (MPU_THRESH // 2):
        mpu_neutral = True
        return "middle"

    if not mpu_neutral:
        return "middle"

    #may need to change a bit
    if abs(ax) > abs(ay):
        if ax > MPU_THRESH:
            mpu_neutral = False
            return "right"
        elif ax < -MPU_THRESH:
            mpu_neutral = False
            return "left"
    else:
        if ay > MPU_THRESH:
            mpu_neutral = False
            return "down"
        elif ay < -MPU_THRESH:
            mpu_neutral = False
            return "up"

    return "middle"
#Buzzy
buzz = Pin(8, Pin.OUT)
buzz_off_time = 0

def beep(ms=35):
    global buzz_off_time
    buzz.value(1)
    buzz_off_time = ticks_ms() + ms

def update_buzzer():
    global buzz_off_time
    if buzz_off_time > 0 and ticks_diff(ticks_ms(), buzz_off_time) >= 0:
        buzz.value(0)
        buzz_off_time = 0

spi = SPI(0, baudrate=20_000_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19))

display = st7789.ST7789(
    spi,
    320,
    240,
    reset=Pin(21, Pin.OUT),
    dc=Pin(20, Pin.OUT),
    cs=Pin(17, Pin.OUT),
    backlight=Pin(10, Pin.OUT),
    rotation=3,
)

display.inversion_mode(False)
display.fill(st7789.BLACK)

START, INIT, PAIR, IDLE, TALK = 0, 1, 2, 3, 4
state = START

#The interrupt
def button_isr(pin):
    global press_start, last_irq, is_holding, held_duration, press_done, back_locked, delay

    now = ticks_ms()
    if ticks_diff(now, last_irq) < debo_ms:
        return
    last_irq = now

    if back_locked:
        return

    if pin.value() == 0:
        press_start = now
        is_holding = True
        press_done = False
    elif pin.value() == 1:
        if is_holding and press_start > 0:
            held_duration = ticks_diff(now, press_start)
            is_holding = False
            press_start = 0
            press_done = True

            if state == INIT and 10 <= held_duration < BACK_HOLD_MS:
                delay = held_duration
            elif state == TALK and held_duration < BACK_HOLD_MS:
                if held_duration < delay:
                    count.append(".")
                else:
                    count.append("-")
#right here bud
butt.irq(trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=button_isr)

#ok maybe debounce
def checkBackButton():
    global state, is_holding, press_done, toggle, back_locked, press_start, back_start

    if back_locked:
        if butt.value() == 1 and ticks_diff(ticks_ms(), last_irq) >= debo_ms:
            back_locked = False
            press_done = False
        return

    if butt.value() == 1:
        back_start = 0
        return

    now = ticks_ms()
    if back_start == 0:
        back_start = now
        return

    if state != START and ticks_diff(now, back_start) >= BACK_HOLD_MS:
        is_holding = False
        press_start = 0
        back_start = 0
        press_done = False
        back_locked = True
        toggle = 1
        state = START
        beep(80)
        display.fill(st7789.BLACK)

def draw_borders():
    display.text(vga8x8, "-" * 40, 5, 0, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, "-" * 40, 5, 231, st7789.WHITE, st7789.BLACK)
    for i in range(25):
        display.text(vga8x8, "|", 0, (i * 10) + 5, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "|", 311, (i * 10) + 6, st7789.WHITE, st7789.BLACK)

    boxes = [(60, 70), (190, 70), (60, 140), (190, 140)]
    for bx, by in boxes:
        display.text(vga8x8, "-" * 8, bx + 6, by, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "-" * 8, bx + 6, by + 30, st7789.WHITE, st7789.BLACK)
        for row in range(3):
            display.text(vga8x8, "|", bx, by + 6 + (row * 8), st7789.WHITE, st7789.BLACK)
            display.text(vga8x8, "|", bx + 68, by + 6 + (row * 8), st7789.WHITE, st7789.BLACK)

def options():
    labels = [
        ("INIT", 82, 83),
        ("PAIR", 212, 83),
        ("IDLE", 82, 153),
        ("TALK", 212, 153),
    ]
    for idx in range(len(labels)):
        text, lx, ly = labels[idx]
        color = st7789.YELLOW if confirm[idx] == 1 else st7789.WHITE
        display.text(vga8x8, text, lx, ly, color, st7789.BLACK)
def draw_diff_menu():
    labels = [
        ("Diff: Easy", 82, 85),
        ("Diff: Normal", 82, 125),
        ("Diff: HARD", 82, 165),
    ]
    for idx in range(len(labels)):
        text, lx, ly = labels[idx]
        color = st7789.YELLOW if choicey == idx else st7789.WHITE
        display.text(vga8x8, text, lx, ly, color, st7789.BLACK)
def draw_game_round():
    display.fill(st7789.BLACK)
    display.text(vga8x8, "SCORE:" + str(score), 10, 32, st7789.GREEN, st7789.BLACK)
    display.text(vga8x8, DiffNames[choicey], 250, 32, st7789.CYAN, st7789.BLACK)

    #Timer bar
    display.rect(60, 10, 202, 14, st7789.WHITE)
    display.fill_rect(61, 11, 200, 12, st7789.GREEN)

    #target
    display.text(vga8x8, "[" + game_char + "]", 148, 122, st7789.YELLOW, st7789.BLACK)

    #options for game
    up_txt = game_options["up"]
    dn_txt = game_options["down"]
    display.text(vga8x8, up_txt, 160 - (len(up_txt) * 4), 58, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, dn_txt, 160 - (len(dn_txt) * 4), 192, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, game_options["left"], 20, 122, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, game_options["right"], 245, 122, st7789.WHITE, st7789.BLACK)        
def draw_pair_options():
    c0 = st7789.YELLOW if pair_choice == 0 else st7789.WHITE
    c1 = st7789.YELLOW if pair_choice == 1 else st7789.WHITE
    display.text(vga8x8, "[ HOST AP ]", 50, 95, c0, st7789.BLACK)
    display.text(vga8x8, "[ JOIN AP ]", 180, 95, c1, st7789.BLACK)
    
def changer(way, current_idx):
    if way == "left":
        return 3 if current_idx == 0 else current_idx - 1
    elif way == "right":
        return 0 if current_idx == 3 else current_idx + 1
    elif way in ("up", "down"):
        return (current_idx + 2) % 4
    return current_idx

def xyMover():
    global status, joy_dir, joy_start, joy_moved, last_repeat
    xValue = xsk.read_u16()
    yValue = ysk.read_u16()

    if xValue <= 600:
        current_dir = "left"
    elif xValue >= 60000:
        current_dir = "right"
    elif yValue <= 600:
        current_dir = "up"
    elif yValue >= 60000:
        current_dir = "down"
    else:
        current_dir = "middle"

    if current_dir == "middle":
        joy_dir = "middle"
        joy_moved = False
        status = "middle"
        return "middle"
    now = ticks_ms()
    if current_dir != joy_dir:
        joy_dir = current_dir
        joy_start = now
        joy_moved = False
        status = "middle"
        return "middle"
    held_time = ticks_diff(now, joy_start)
    if not joy_moved and held_time >= 20:
        joy_moved = True
        last_repeat = now
        status = joy_dir
        return joy_dir
    if joy_moved and held_time >= 400 and ticks_diff(now, last_repeat) >= 150:
        last_repeat = now
        status = joy_dir
        return joy_dir

    status = "middle"
    return "middle"

def decode_morse(seq_str):
    if not seq_str:
        return ""
    if seq_str in morse:
        return CHARS[morse.index(seq_str)]
    return "?"

#fsm starts now actually
def stateMenu():
    global toggle, state, press_done, select

    if toggle == 0:
        display.text(vga8x8, "This is just a demo, excuse me", 20, 50, st7789.WHITE, st7789.BLACK)
        if press_done:
            press_done = False
            toggle = 1
            beep(30)
            display.fill(st7789.BLACK)
        return

    if toggle == 1:
        draw_borders()
        options()
        toggle = 2

    select = xyMover()
    if select != "middle":
        active_idx = confirm.index(1)
        new_idx = changer(select, active_idx)
        confirm[active_idx] = 0
        confirm[new_idx] = 1
        options()

    if press_done:
        press_done = False
        chosen_idx = confirm.index(1)
        state = chosen_idx + 1
        toggle = 0
        beep(30)
        display.fill(st7789.BLACK)

def stateInit():
    global press_done, toggle

    if toggle == 0:
        display.fill(st7789.BLACK)
        display.text(vga8x8, "INIT: Hold button for delay", 20, 40, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "Delay: " + str(delay) + " ms", 20, 70, st7789.YELLOW, st7789.BLACK)
        display.text(vga8x8, "Hold 2s to go back", 20, 190, st7789.WHITE, st7789.BLACK)
        toggle = 1

    if press_done:
        press_done = False
        beep(30)
        display.fill_rect(20, 70, 280, 16, st7789.BLACK)
        display.text(vga8x8, "Saved: " + str(delay) + " ms", 20, 70, st7789.GREEN, st7789.BLACK)

def statePair():
    global toggle, pair_choice, press_done, select, net_role, wlan, server_sock, peer_sock, state

    if toggle == 0:
        display.fill(st7789.BLACK)
        display.text(vga8x8, "PAIR: Select CYW43439 Mode", 20, 40, st7789.WHITE, st7789.BLACK)
        draw_pair_options()
        display.text(vga8x8, "Hold 2s to go back", 20, 190, st7789.WHITE, st7789.BLACK)
        toggle = 1

    if toggle == 1:
        select = xyMover()
        if select in ("left", "right"):
            pair_choice = 1 - pair_choice
            draw_pair_options()

        if press_done:
            press_done = False
            beep(30)
            display.fill_rect(20, 130, 280, 30, st7789.BLACK)

            if pair_choice == 0:
                if peer_sock:
                    try:
                        peer_sock.close()
                    except OSError:
                        pass
                    peer_sock = None
                if server_sock:
                    try:
                        server_sock.close()
                    except OSError:
                        pass
                    server_sock = None

                net_role = "AP"
                wlan = network.WLAN(network.AP_IF)
                wlan.config(essid=SSID, password=PASSWORD)
                wlan.active(True)
                while not wlan.active():
                    pass

                server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server_sock.bind(("0.0.0.0", PORT))
                server_sock.listen(1)
                server_sock.setblocking(False)

                display.text(vga8x8, "AP Open! Waiting for peer...", 20, 135, st7789.GREEN, st7789.BLACK)
                toggle = 2
            else:
                net_role = "STA"
                wlan = network.WLAN(network.STA_IF)
                wlan.active(True)
                wlan.connect(SSID, PASSWORD)
                display.text(vga8x8, "Connecting to AP...", 20, 135, st7789.YELLOW, st7789.BLACK)
                toggle = 3

    elif toggle == 2:
        try:
            conn, addr = server_sock.accept()
            conn.setblocking(False)
            peer_sock = conn
            state = TALK
            toggle = 0
            beep(60)
            display.fill(st7789.BLACK)
        except OSError:
            pass

    elif toggle == 3:
        if wlan.isconnected():
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect(("192.168.4.1", PORT))
                s.setblocking(False)
                peer_sock = s
                state = TALK
                toggle = 0
                beep(60)
                display.fill(st7789.BLACK)
            except OSError:
                pass
def load_highScores():
    global highScores
    try:
        with open(HighScoreFile, "r") as f:
            data = json.load(f)
        if isinstance(data, list) and len(data) == 3:
            highScores = [int(x) for x in data]
    except (OSError, ValueError):
        highScores = [0, 0, 0]

def save_highScores():
    try:
        with open(HighScoreFile, "w") as f:
            json.dump(highScores, f)
    except OSError:
        pass
def game1Randomizer(diff_level):
    global game_char, game_options, correct_dir, q_time_ms, q_start_ms, last_bar_w

    target_idx = random.randint(0, len(CHARS) - 1)
    game_char = CHARS[target_idx]
    correct_morse = morse[target_idx]

    #wrong options
    wrong_indices = []
    while len(wrong_indices) < 3:
        r = random.randint(0, len(CHARS) - 1)
        if r != target_idx and r not in wrong_indices:
            wrong_indices.append(r)

    choices = [correct_morse] + [morse[i] for i in wrong_indices]

    for i in range(3, 0, -1):
        j = random.randint(0, i)
        choices[i], choices[j] = choices[j], choices[i]

    dirs = ["up", "down", "left", "right"]
    game_options = {dirs[i]: choices[i] for i in range(4)}
    correct_dir = dirs[choices.index(correct_morse)]
    if diff_level == 0:
        q_time_ms = random.randint(4, 10) * 1000
    elif diff_level == 1:
        q_time_ms = random.randint(3, 8) * 1000
    else:
        q_time_ms = random.randint(2, 5) * 1000

    last_bar_w = -1
    start_game_timer(q_time_ms)
    
def end_game():
    global toggle, is_new_high
    stop_game_timer()
    beep(250)
    is_new_high = False
    if score > highScores[choicey]:
        highScores[choicey] = score
        save_highScores()
        is_new_high = True

    display.fill(st7789.BLACK)
    display.text(vga8x8, "GAME OVER!", 115, 45, st7789.RED, st7789.BLACK)
    display.text(vga8x8, "Difficulty: " + DiffNames[choicey], 75, 85, st7789.CYAN, st7789.BLACK)
    display.text(vga8x8, "Correct:    " + str(score), 75, 110, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, "High Score: " + str(highScores[choicey]), 75, 135, st7789.YELLOW, st7789.BLACK)

    if is_new_high:
        display.text(vga8x8, "NEW HIGH SCORE!", 95, 160, st7789.GREEN, st7789.BLACK)

    display.text(vga8x8, "Press button to retry", 70, 195, st7789.WHITE, st7789.BLACK)
    display.text(vga8x8, "Hold 2s for menu", 90, 212, st7789.WHITE, st7789.BLACK)
    toggle = 3

def stop_game_timer():
    global game_timer_active
    game_timer_active = False
    try:
        game_timer.deinit()
    except Exception:
        pass

def game_timer_isr(t):
    global game_time_left_ms, game_timed_out
    if not game_timer_active or game_timed_out:
        return

    game_time_left_ms -= TIMER_TICK_MS
    if game_time_left_ms <= 0:
        game_time_left_ms = 0
        game_timed_out = True

def start_game_timer(duration_ms):
    global game_time_left_ms, game_timed_out, game_timer_active
    stop_game_timer()
    game_time_left_ms = duration_ms
    game_timed_out = False
    game_timer_active = True
    game_timer.init(period=TIMER_TICK_MS, mode=Timer.PERIODIC, callback=game_timer_isr)
def stateGames():
    global toggle, state, press_done, select, choicey, score, last_bar_w, mpu_neutral
    if toggle == 0:
        load_highScores()
        display.fill(st7789.BLACK)
        display.text(vga8x8, "TIME ATTACK - TILT MORSE", 55, 25, st7789.GREEN, st7789.BLACK)
        if not mpu_ready:
            display.text(vga8x8, "WARN: MPU6050 not found", 60, 48, st7789.RED, st7789.BLACK)
        draw_diff_menu()
        display.text(vga8x8, "Press btn to start | Hold 2s:Back", 25, 210, st7789.WHITE, st7789.BLACK)
        toggle = 1
    elif toggle == 1:
        select = xyMover()
        if select == "up":
            choicey = (choicey - 1) % 3
            draw_diff_menu()
        elif select == "down":
            choicey = (choicey + 1) % 3
            draw_diff_menu()

        if press_done:
            press_done = False
            score = 0
            mpu_neutral = True
            beep(30)
            game1Randomizer(choicey)
            draw_game_round()
            toggle = 2
#game
    elif toggle == 2:
        if game_timed_out:
            end_game()
            return

#timer shrink
        remaining_ms = game_time_left_ms
        remaining_ratio = remaining_ms / q_time_ms if q_time_ms > 0 else 0
        bar_w = int(200 * remaining_ratio)
        if bar_w != last_bar_w:
            bar_color = st7789.GREEN if remaining_ratio > 0.35 else st7789.RED
            display.fill_rect(61, 11, bar_w, 12, bar_color)
            if bar_w < 200:
                display.fill_rect(61 + bar_w, 11, 200 - bar_w, 12, st7789.BLACK)
            last_bar_w = bar_w
        tilt_dir = read_mpu_dir()
        if tilt_dir != "middle":
            if tilt_dir == correct_dir:
                stop_game_timer()
                score += 1
                beep(35)
                game1Randomizer(choicey)
                draw_game_round()
            else:
                end_game()
    #game over
    elif toggle == 3:
        if press_done:
            press_done = False
            beep(30)
            toggle = 0
    
def draw_guide_rows():
    for row_idx in range(3):
        row_str= GUIDE_ROWS[row_idx]
        offset= guide_pos % len(row_str)
        window= (row_str + row_str)[offset : offset + 35]
        display.text(vga8x8, window, 20, 132 + (row_idx * 12), st7789.WHITE, st7789.BLACK)

def stateTalk():
    global press_done, toggle, peer_sock, count, myMsg, peer_msg, zsk_start, zsk_acted, select, guide_pos

    if toggle == 0:
        display.fill(st7789.BLACK)
        link_txt = "LINKED (" + str(net_role) + ")" if peer_sock else "OFFLINE"
        display.text(vga8x8, "TALK - " + link_txt, 20, 12, st7789.GREEN if peer_sock else st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "PEER: " + peer_msg, 20, 38, st7789.CYAN, st7789.BLACK)
        display.text(vga8x8, "MSG:  " + myMsg.replace(" ", "_"), 20, 64, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "CODE: " + "".join(count), 20, 90, st7789.YELLOW, st7789.BLACK)
        display.text(vga8x8, "       " + decode_morse("".join(count)), 20, 112, st7789.GREEN, st7789.BLACK)
        draw_guide_rows()
        display.text(vga8x8, "L3:Confirm Hold:Send L:Del R:Spc", 20, 185, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "UD:Scroll  Hold B:Back", 20, 205, st7789.WHITE, st7789.BLACK)
        toggle = 1

    need_redraw = False
    now = ticks_ms()

    #interrupt handler did the .-
    if press_done:
        press_done = False
        beep(25)
        need_redraw = True

    #joystick shiz
    select = xyMover()
    if select == "left":
        if len(count) > 0:
            count.pop()
            beep(20)
            need_redraw = True
        elif len(myMsg) > 0:
            myMsg = myMsg[:-1]
            beep(20)
            need_redraw = True
    elif select == "right":
        count.clear()
        myMsg += " "
        beep(20)
        need_redraw = True
    elif select == "up":
        guide_pos += 3
        draw_guide_rows()
    elif select == "down":
        guide_pos -= 3
        draw_guide_rows()

    #l3 sending with debounce
    if zsk.value() == 0:
        if zsk_start == 0:
            zsk_start = now
            zsk_acted = False
        elif not zsk_acted and ticks_diff(now, zsk_start) >= ZSK_SEND_MS:
            zsk_acted = True
            if len(myMsg) > 0:
                if peer_sock:
                    try:
                        peer_sock.send((myMsg + "\n").encode())
                    except OSError:
                        pass
                myMsg = ""
                count.clear()
                beep(70)
                need_redraw = True
    else:
        if zsk_start > 0:
            held_sw = ticks_diff(now, zsk_start)
            if not zsk_acted and held_sw >= ZSK_DEBO_MS:
                letter = decode_morse("".join(count))
                if letter and letter != "?":
                    myMsg += letter
                    count.clear()
                    beep(35)
                    need_redraw = True
            zsk_start = 0
            zsk_acted = False

    #get message, beep
    if peer_sock:
        try:
            data = peer_sock.recv(64)
            if data:
                incoming = data.decode().strip("\r\n")
                if incoming:
                    peer_msg = incoming
                    beep(50)
                    need_redraw = True
        except OSError:
            pass

    #prevents bad things on screen trust
    if need_redraw:
        display.fill_rect(20, 38, 280, 92, st7789.BLACK)
        display.text(vga8x8, "PEER: " + peer_msg, 20, 38, st7789.CYAN, st7789.BLACK)
        display.text(vga8x8, "MSG:  " + myMsg.replace(" ", "_"), 20, 64, st7789.WHITE, st7789.BLACK)
        display.text(vga8x8, "CODE: " + "".join(count), 20, 90, st7789.YELLOW, st7789.BLACK)
        display.text(vga8x8, "       " + decode_morse("".join(count)), 20, 112, st7789.GREEN, st7789.BLACK)

fsm = {
    START: stateMenu,
    INIT: stateInit,
    PAIR: statePair,
    IDLE: stateGames,
    TALK: stateTalk,
}
def main():
    while True:
        update_buzzer()
        checkBackButton()
        fsm[state]()
        
if __name__ == "__main__":
    main()
