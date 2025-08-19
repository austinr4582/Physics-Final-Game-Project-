import random
from pygame import Vector2, Vector3
from physics_objects import *

marble_start_vel  = Vector2(50,0)
marble_start_avel = 100

def makeMarbles(pos: Vector2, color: Vector3):
    circle = UniformCircle(pos= pos, vel=marble_start_vel.copy(), avel=marble_start_avel, radius=15,
                           color=color, type = "Marble",
                           width=0, nstripes= 3, stripe_color=(255,255,255), stripe_width = 5)
    
    return circle
