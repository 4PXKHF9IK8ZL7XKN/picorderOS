#!/usr/bin/python
# -*- coding: UTF-8 -*-

import sys
import time
import os
import socket
import ast

from gpiozero import *
from evdev import UInput, AbsInfo, ecodes as e

from pathlib import Path

pid_ = os.getpid()
UID = os.getuid()

CST816D_LCD_TOUCH_MAX_POINTS = 2
rotation = 270

# Anpassen an die tatsächlichen Maximalwerte deines Touchpanels:
MAX_X = 320
MAX_Y = 240

caps = {
    e.EV_KEY: [e.BTN_TOUCH],
    e.EV_ABS: [
        (e.ABS_X, AbsInfo(0, 0, MAX_X - 1, 0, 0, 0)),
        (e.ABS_Y, AbsInfo(0, 0, MAX_Y - 1, 0, 0, 0)),
    ],
}

          
def rotate_touch(x, y, width, height, rotation):
    if rotation == 0:
        return x, y
    elif rotation == 90:      # im Uhrzeigersinn
        return height - 1 - y, x
    elif rotation == 180:
        return width - 1 - x, height - 1 - y
    elif rotation == 270:     # im Uhrzeigersinn
        return y, width - 1 - x
    else:
        raise ValueError("rotation muss 0, 90, 180 oder 270 sein")  


try:
    with open(f"/var/run/user/{UID}/touch_sock.pid", "x", encoding="utf-8") as pid_file:
        pid_file.write(str(pid_))
        pid_file.close()
except Exception:
    pass   
    
try:
    with open(f"/var/run/user/{UID}/touch_sock.pid", "w", encoding="utf-8") as pid_file:
        pid_file.write(str(pid_))
        pid_file.close()
except Exception:
    pass       
    
        
try:       
    os.mkdir(f"/var/run/user/{UID}/{pid_}/")
except Exception:
    pass   
 
 
SOCKET_PATH = f"/var/run/user/{UID}/{pid_}/touch_sock"

# Einen alten Socket-Eintrag entfernen, falls ein vorheriger Lauf
# nicht sauber beendet wurde.
try:
    os.unlink(SOCKET_PATH)
except FileNotFoundError:
    pass

with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
    server.bind(SOCKET_PATH)
    os.chmod(SOCKET_PATH, 0o600)  # Zugriff nur für den Besitzer
    server.listen()

    print(f"Warte auf Verbindung {pid_} an {SOCKET_PATH}")
    was_pressed = False
    pressed = False
    
    with UInput(
        events=caps,
        name="CST816D Touchscreen",
        input_props=[e.INPUT_PROP_DIRECT],
        ) as ui: 

            while True:
                connection, _ = server.accept()
                with connection:
                    data = connection.recv(4096)
                    if not data:
                        continue

                    message = data.decode("utf-8")
                    print("Empfangen:", message)
                    point_str, coordinates_str = message.split('#')
                    point = ast.literal_eval(point_str)
                    coordinates = ast.literal_eval(coordinates_str)    
                    if point != 0 and coordinates:
                        pressed = True
                        # Begrenze Werte auf den angegebenen Bereich.
                        xi = max(0, min(MAX_X - 1, int(coordinates[0]['x'])))
                        yi = max(0, min(MAX_Y - 1, int(coordinates[0]['y'])))
                        
                        x, y = rotate_touch(xi, yi, MAX_Y, MAX_X, rotation=270)

                        ui.write(e.EV_KEY, e.BTN_TOUCH, 1)
                        ui.write(e.EV_ABS, e.ABS_X, x)
                        ui.write(e.EV_ABS, e.ABS_Y, y)
                        ui.syn()
                        #print(f"point 1 coordinates: x={coordinates[0]['x']}, y={coordinates[0]['y']}")
                    else:
                        was_pressed = False
                        ui.write(e.EV_KEY, e.BTN_TOUCH, 0)
                        ui.syn()
                    was_pressed = pressed
                        
                    time.sleep(0.02)
                    connection.sendall(b"OK\n")
    
    

