import pygame
from pygame.math import Vector2
import itertools
import math
from physics_objects import Circle  # copy in physics_objects.py from your previous project
import pygame.math
import math
import itertools


class SingleForce:
    def __init__(self, objects=[]):
        self.objects = objects

    def apply(self, dt): 
        for obj in self.objects:
            self.force(obj, dt) 

    def apply(self): 
        for obj in self.objects:
            self.force(obj)  

class PairForce:
    def __init__(self, pairs=None, **kwargs):
        self.pairs = pairs if pairs is not None else []
        super().__init__(**kwargs)

    def apply(self):
        for a, b in self.pairs:
            force = self.force(a, b)
            a.add_force(force)  
            b.add_force(-force)  

    def force(self, a, b):
        raise NotImplementedError("Is there a force method?")


        


class BondForce:
    def __init__(self, pairs=[]):
        # pairs has the format print
        # [[obj1, obj2], [obj3, obj4], ... ] 
        # ^ each pair representing a bond between two objects
        if any(len(p) != 2 for p in pairs):
            raise("pairs needs to be a list of pairs")
        self.pairs = pairs

    def apply(self):
        # Loop over all *pairs* from the pairs list.  
        # Apply the force to each member of the pair respecting Newton's 3rd Law.
        for a,b in self.pairs:
            self.force(a,b)
        
# Add Gravity, SpringForce, SpringRepulsion, AirDrag
class Gravity(SingleForce):
    def __init__(self, gravity = (0,0), **kwargs):
        super().__init__(**kwargs)
        self.gravity = Vector2(gravity)

    def force(self, obj):
        obj.add_force(obj.mass * self.gravity) 
        

class Container(SingleForce):
    def __init__(self, rect = (0,0,0,0), stiffness = 0, **kwargs):
        super().__init__(**kwargs)
        self.rect = rect
        self.x, self.y, self.width, self.height = rect
        self.stiffness = stiffness

    def force(self, obj):
        #Left edge
        overlap = self.x - obj.pos.x + obj.radius
        if overlap > 0:
            obj.add_force((self.stiffness*overlap, 0))

        #Right edge
        overlap = self.x + obj.pos.x + obj.radius - (self.x + self.width)
        if overlap > 0:
            obj.add_force((-self.stiffness*overlap, 0))

        #Top edge
        overlap = self.y - obj.pos.y + obj.radius
        if overlap > 0:
            obj.add_force((0,self.stiffness*overlap))

        #Bottom edge
        overlap = obj.pos.y + obj.radius - (self.y + self.height)
        if overlap > 0:
            obj.add_force((0,-self.stiffness*overlap))
        
    
    def draw(self, window, color=(255,255,255), width=1):
        pygame.draw.rect(window, color, self.rect, width)
    

class LennardJones(PairForce):
    def __init__(self, epsilon = 1, sigma = 1, n = 3,**kwargs):
        super().__init__(**kwargs)
        self.epsilon = epsilon
        self.sigma = sigma
        self.n = n

    def force(self, a, b):
        r = a.pos - b.pos
        rmag = r.magnitude()
        thing = (self.sigma/rmag)**self.n
        force = self.epsilon * self.n * r.normalize() / rmag * thing * (2 * thing - 1)
        a.add_force(force)
        #b will get equal and opposite force (noewtons 3rd law)
        b.add_force(-force)
    
    
class HarmonicBonds(BondForce):
    def __init__(self, length = 0, stiffness = 0, **kwargs):
        super().__init__(**kwargs)
        self.length = length
        self.stiffness = stiffness

    def force(self, a, b):
        r = a.pos - b.pos
        force = -self.stiffness * (r.magnitude() - self.length)*r.normalize()
        a.add_force(force)
        b.add_force(-force) 
    
    def draw(self, window, color=(255,255,255), width=1):
        for a,b in self.pairs:
            pygame.draw.line(window, color, a.pos, b.pos, width)

#Spring Force
class SpringForce(BondForce):
    def __init__(self, length=0, stiffness=0, damping=0, **kwargs):
        super().__init__(**kwargs)
        self.length = length
        self.stiffness = stiffness
        self.damping = damping

    def force(self, a, b):
        r = a.pos - b.pos
        r_magnitude = r.length()
        r_normalized = r.normalize() if r_magnitude != 0 else pygame.math.Vector2(0, 0)

        #Calculate the spring force
        #F_spring=[-k(|r|-l)-bv⋅r ̂ ] r ̂
        spring_force_magnitude = -self.stiffness * (r_magnitude - self.length)
        damping_force_magnitude = -self.damping * (a.vel - b.vel).dot(r_normalized)
        total_force_magnitude = spring_force_magnitude + damping_force_magnitude

        #Calculate the final force vector
        force = total_force_magnitude * r_normalized

        a.add_force(force)
        b.add_force(-force)

    def draw(self, window, color=(255,255,255), width=1):
        for a,b in self.pairs:
            pygame.draw.line(window, color, a.pos, b.pos, width)


#Air Drag
class AirDrag(SingleForce):
    def __init__(self, objects=None, drag_coefficient=0.04, air_density=0.12, cross_sectional_area=0.03, **kwargs):
        super().__init__(objects=objects, **kwargs)
        self.drag_coefficient = drag_coefficient
        self.air_density = air_density
        self.cross_sectional_area = cross_sectional_area
        self.wind_velocity = Vector2(0, 0)  

    def apply(self):
        for obj in self.objects:
            if not obj.fixed:
                #Calculate relative velocity object velocity - wind velocity
                relative_velocity = obj.vel - self.wind_velocity
                speed = relative_velocity.length()
                if speed > 0:
                    #Calculate air drag force
                    drag_force_magnitude = 0.5 * self.drag_coefficient * self.air_density * self.cross_sectional_area * speed**2
                    drag_force = -drag_force_magnitude * relative_velocity.normalize()
                    obj.add_force(drag_force)
    
#Spring Repulsion
class SpringRepulsion(PairForce):
    def __init__(self, pairs=None, stiffness=2.0, **kwargs):
        super().__init__(pairs=pairs, **kwargs)
        self.stiffness = stiffness

    def force(self, a, b):
        r = a.pos - b.pos
        distance = r.length()
        overlap = (a.radius + b.radius) - distance

        if overlap > 0:
            # Calculate the repulsive force
            force_magnitude = self.stiffness * overlap
            force = force_magnitude * r.normalize()
            return force
        else:
            return Vector2(0, 0)
        
class RollingFriction(SingleForce):
    def __init__(self, mu = 1.2, g=9.8, **kwargs):
        super().__init__(**kwargs)
        self.mu = mu  # Coefficient of rolling friction
        self.g = g  # Acceleration due to gravity

    def force(self, obj, dt):
        if obj.vel.length() > 0:  
            v_hat = obj.vel.normalize() 
            #Calculate the friction force magnitude
            friction_magnitude = min(
                self.mu * obj.mass * self.g, 
                (obj.mass * obj.vel.length() / dt) + obj.force.dot(v_hat)  
            )
            #Apply the friction force
            obj.add_force(-v_hat * friction_magnitude)

    def apply(self, dt):
        for obj in self.objects:
            self.force(obj, dt)