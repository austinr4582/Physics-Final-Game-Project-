import random
import pygame
from pygame.constants import *
from pygame.math import Vector2
from physics_objects import *
from tiled_helper_json import Circle, Wall, Polygon, load_tmj_to_objects
import contact
import variables
from marbles import *
import marbles
from forces import Gravity, RollingFriction
import itertools
from variables import *

pygame.init()
pygame.font.init()
objects, (width, height) = load_tmj_to_objects("MarbleMaze.tmj")
window = pygame.display.set_mode([width, height])

# Fonts
font = pygame.font.SysFont(None, 36)

# Colors

# Variables
score = 0
win = False

# Clock object for timing
clock = pygame.time.Clock()
fps = 60
dt = 1 / fps

# OBJECTS
# walls
walls = [o for o in objects if o.type == "Wall"]
# bounce objects
bounces = [o for o in objects if o.type == "Bounce"]
# floor
floors = [o for o in objects if o.type == "Floor"]
# start
start = next((o for o in objects if o.type == "Start"), None)
# end
# pillars
pillars = [o for o in objects if o.type == "Pillar"]
pillar_original_y = {pillar: pillar.pos.y for pillar in pillars}
pillar_moved_down = {pillar: 0 for pillar in pillars}
for pillar in pillars:
    pillar.velocity = Vector2(0, 0)
# re-pillars
re_pillars = [o for o in objects if o.type == "Re-Pillar"]
re_pillar_original_y = {rp: rp.pos.y for rp in re_pillars}
re_pillar_moved_up = {rp: 0 for rp in re_pillars}
for re_pillar in re_pillars:
    re_pillar.velocity = Vector2(0, 0)
    
# kill
# flippers
max_angle = 150
max_Acceleration = 45000
flippers = [o for o in objects if o.type == "Flipper"]
for flipper in flippers:
    flipper.avel = 0
    flipper.min_angle = math.radians(-max_angle)
    flipper.max_angle = math.radians(max_angle)
    flipper.acceleration = math.radians(max_Acceleration)
    flipper.return_acceleration = math.radians(-max_Acceleration)
    flipper.is_active = False
    
# beams
beams = [o for o in objects if o.type == "Beam"]
for beam in beams:
    beam.angular_acceleration = 1000  
    beam.damping = 0.95
    beam.max_angular_speed = 200 
    
# marbles
amount = 5

for i in range(amount):
    color = pygame.Vector3(random.randint(100, 255), random.randint(100, 255),
                          random.randint(100, 255))
    marble = marbles.makeMarbles(start.pos, color)
    marble.mass = 50
    objects.append(marble)

gravity_strength = 980 * math.sin(math.radians(6.5))
gravity = Gravity(gravity=(0, gravity_strength))
gravity.objects = [o for o in objects if o.mass != math.inf]
gravity.apply()

coeff_of_friction = 0.3
friction = RollingFriction(mu=coeff_of_friction, g=980)

# Pillar Control Variables
pillar_max_down_move = 30
is_pillar_moving_down = False
is_re_pillar_moving_up = False
pillar_acceleration = 1000
pillar_max_vel = 200
# Stops the Jittered effect that happens when the pillars were close to
# Their original positon
position_threshold = 0.1

# flipper Control Variables
flipper_q_key_pressed = False

# beam control variables
beam_r_key_pressed = False
beam_t_key_pressed = False

### FINAL VARIABLES
marble_end_count = amount

# Game loop
running = True
while running:
    pygame.display.update()
    clock.tick(fps)
    window.fill(variables.BLACK)

    # EVENTS
    while event := pygame.event.poll():
        if event.type == QUIT:
            running = False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

        ## CONTROL flipper
        if event.type == pygame.KEYDOWN and event.key == pygame.K_q:
            flipper_q_key_pressed = True
        if event.type == pygame.KEYUP and event.key == pygame.K_q:
            flipper_q_key_pressed = False
            
            
        ## CONTROL PILLAR
        if event.type == pygame.KEYDOWN and event.key == pygame.K_w:
            is_pillar_moving_down = True
        if event.type == pygame.KEYUP and event.key == pygame.K_w:
            is_pillar_moving_down = False

        ## CONTROL RE-PILLAR
        if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
            is_re_pillar_moving_up = True
        if event.type == pygame.KEYUP and event.key == pygame.K_e:
            is_re_pillar_moving_up = False


       ## CONTROL BEAM
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            beam_r_key_pressed = True
        if event.type == pygame.KEYUP and event.key == pygame.K_r:
            beam_r_key_pressed = False

        ## CONTROL BEAM
        if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
            beam_t_key_pressed = True
        if event.type == pygame.KEYUP and event.key == pygame.K_t:
            beam_t_key_pressed = False
            
        ## RESET
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and win:
            win = False
            score = 0
            amount = amount
            for i in range(amount):
                color = pygame.Vector3(random.randint(100, 255), random.randint(100, 255),
                                    random.randint(100, 255))
                marble = marbles.makeMarbles(start.pos, color)
                marble.mass = 50
                objects.append(marble)
            
    # KEY STATE - Control Pillar Movement
    if is_pillar_moving_down:
        for pillar in pillars:
            ### Apply acceleration
            pillar.vel.y += pillar_acceleration * dt
            #print("APPLYING ACCEL")
            ## Check for hitting Threshold
            if pillar.pos.y > pillar_original_y[pillar] + pillar_max_down_move:
                pillar.vel.y = 0
                pillar.pos.y = pillar_original_y[pillar] + pillar_max_down_move
    else:
        # Slowly return pillars to their original positions
        for pillar in pillars:
            ### Apply Acceleration Upwards
            pillar.vel.y -= pillar_acceleration * dt
            ### Check for Threshold
            if pillar.pos.y <= pillar_original_y[pillar]:
                pillar.vel.y = 0
                pillar.pos.y = pillar_original_y[pillar]

    # KEY STATE - Control re_Pillar Movement
    if is_re_pillar_moving_up:
        for re_pillar in re_pillars:
            ### Apply acceleration
            re_pillar.vel.y += (pillar_acceleration) * dt
            #print("APPLYING RE-ACCEL")
            ## Check for hitting Threshold
            if re_pillar.pos.y > re_pillar_original_y[re_pillar] - pillar_max_down_move:
                re_pillar.vel.y = 0
                re_pillar.pos.y = re_pillar_original_y[
                    re_pillar] - pillar_max_down_move
    else:
        # Slowly return pillars to their original positions
        for re_pillar in re_pillars:
            ### Apply Acceleration Upwards
            re_pillar.vel.y += (pillar_acceleration) * dt
            ### Check for Threshold
            if re_pillar.pos.y >= re_pillar_original_y[re_pillar]:
                re_pillar.vel.y = 0
                re_pillar.pos.y = re_pillar_original_y[re_pillar]

    # CONTROL FLIPPERS
    for flipper in flippers:
        if flipper_q_key_pressed:
            # Reverse the acceleration direction
            flipper.avel -= flipper.acceleration * dt
        else:
            # Reverse the return acceleration direction
            flipper.avel -= flipper.return_acceleration * dt

        if flipper.angle < flipper.min_angle:
            flipper.angle = flipper.min_angle
            flipper.avel = 0
        elif flipper.angle > flipper.max_angle:
            flipper.angle = flipper.max_angle
            flipper.avel = 0

# KEY STATE - Control beam Rotation
    for beam in beams:
        if beam_r_key_pressed:
            beam.avel += beam.angular_acceleration * dt
        elif beam_t_key_pressed:
            beam.avel -= beam.angular_acceleration * dt
        else:
            beam.avel *= beam.damping 

        # Cap the angular velocity
        if beam.avel > beam.max_angular_speed:
            beam.avel = beam.max_angular_speed
        elif beam.avel < -beam.max_angular_speed:
            beam.avel = -beam.max_angular_speed

        beam.angle += beam.avel * dt 

    # PHYSICS
    # Apply gravity to all objects with finite mass in each frame
    # gravity.objects = [o for o in objects if o.mass != math.inf]
    # gravity.apply()

    for o in objects:
        if o.type == "Marble":
            gravity.force(o)
            friction.apply(dt)

    for o in objects:
        # if o.name == "P1":
        #     print("Mass"  , o.mass)
        #     print("Pos: " , o.pos)
        #     print("Vel: " , o.vel)
        #     print("AVel: ", o.avel)
        if o.type == "Marble":
            # print(o.mass)
            pass

    # Update all objects based on their forces and velocities
    for o in objects:
        o.update(dt)
        o.clear_force()

    # CONTACTS
    overlap = False
    contacts = []

    for a, b in itertools.combinations(objects, 2):
        a: PhysicsObject
        b: PhysicsObject
        
        ### MARBLE / MARBLE
        if (a.type == "Marble" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=1.0, friction=1.0)
                            
        ### MARBLE / FR
        if (a.type == "Marble" and b.name == "FR") or (a.name == "FR" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=0.5, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel = 333
                elif b.type == "Marble":
                    b.avel = 333
        
        ### FOR MARBLE AND FL
        if (a.type == "Marble" and b.name == "FL") or (a.name == "FL" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel = -333
                elif b.type == "Marble":
                    b.avel = -333 
        
        ### FOR MARBLE AND BEAM
        if (a.type == "Marble" and b.name == "FL") or (a.name == "FL" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel = -333
                elif b.type == "Marble":
                    b.avel = -333
                    
        ### FOR MARBLE AND PILLARS
        if (a.type == "Marble" and b.type == "Pillar") or (a.type == "Pillar" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5)
            if bool(c):
                if a.type == "Pillar":
                    a.vel.x = 0
                elif b.type == "Pillar":
                    a.vel.x = 0   
                     
        ### FOR MARBLE / RE-PILLARS
        if (a.type == "Marble" and b.type == "Re-Pillar") or (a.type == "Re-Pillar" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5)
            if bool(c):
                if a.type == "Re-Pillar":
                    a.vel.x = 0
                elif b.type == "Re-Pillar":
                    a.vel.x = 0 
                    
        ### MARBLE /PILLARS
        if (a.type == "Marble" and b.type == "Beam") or (a.type == "Beam" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=0.5, friction=0.0)
            
        ### MARBLE / WALL
        if (a.type == "Marble" and b.type == "Wall") or (a.type == "Wall" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, rebound=10, restitution=0.5, friction=0.5)
            
        ### MARBLE / FLIPPERS
        if (a.type == "Marble" and b.type == "Flipper") or (a.type == "Flipper" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, restitution=0.5, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel *= 0.90
                elif b.type == "Marble":
                    b.avel *= 0.90
                    
        ### MARBLE / BOUNCE RIGHT
        if (a.type == "Marble" and b.name == "BR") or (a.name == "BR" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, rebound=50, restitution=0.5, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel = 333
                elif b.type == "Marble":
                    b.avel = 333
                
        ### MARBLE / BOUNCE LEFT
        if (a.type == "Marble" and b.name == "BL") or (a.name == "BL" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=True, rebound=50, restitution=0.5, friction=0.5)
            if bool(c):
                if a.type == "Marble":
                    a.avel = -333
                elif b.type == "Marble":
                    b.avel = -333
        
        ### MARBLE / END
        if (a.type == "Marble" and b.type == "End") or (a.type == "End" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=False)
            if bool(c) and a.type == "Marble":
                marble_end_count -= 1
                objects.remove(a)
                score += 1
                if marble_end_count <= 0:
                    win = True
                    
            if bool(c) and b.type == "Marble":
                marble_end_count -= 1
                objects.remove(b)
                score += 1
                if marble_end_count <= 0:
                    win = True
        ### MARBLE / KILL
        if (a.type == "Marble" and b.type == "Kill") or (a.type == "Kill" and b.type == "Marble"):
            c = contact.generate(a, b, resolve=False)
            if bool(c):
                if a.type == "Marble":
                    a.pos = start.pos.copy()
                    a.vel = marble_start_vel.copy()
                    a.avel = marble_start_avel
                if b.type == "Marble":
                    b.pos = start.pos.copy()
                    b.vel = marble_start_vel.copy()
                    b.avel = marble_start_avel
    # GRAPHICS
    ## Clear window
    ## Draw objects
    for o in objects:
        o.draw(window)

     ## Draw Text
    if win:
            label = font.render("You Win! Play again? Press Space", True, WHITE)
            window.blit(label, (width//2 - 120, height//2))

    marble_text = font.render(f"Marbles remaining: {score} / {amount}", True, WHITE)
    window.blit(marble_text, (100, 60))
