from pygame.math import Vector2
import pygame
import math

class PhysicsObject:

    def __init__(self, mass = 1, pos = (0,0), vel = (0,0), force = (0,0), momi = math.inf, angle = 0, avel = 0):
        self.mass = mass
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.force = Vector2(force)
        self.momi = momi
        self.angle = angle
        self.avel = avel
        self.torque = 0
    
    def set(self, pos = None, angle = None):
        if pos is not None:
            self.pos = Vector2(pos)
        if angle is not None:
            self.angle = angle

    def clear_force(self):
        self.force *= 0
        self.torque *= 0

    def add_force(self, force):
        self.force += force
    
    def impulse(self, impulse, point = None):
        # Delta v = J / m
        self.vel += impulse / self.mass
        if point is not None:
            # Calculate s
            s = point - self.pos
            #Calculate avel: delta omega = s cross J / I
            self.avel += math.degrees(s.cross(impulse) / self.momi)

    # def delta_pos(self, delta):
    #     # change position by delta


    # def set_pos(self, pos):
    #     # Set a new position as a Vector 2
    #     self.pos = pos

    

    def update(self, dt):
        # update velocity using the current force
        self.vel += (self.force/self.mass) * dt
        # update position using the newly updated velocity
        self.pos += self.vel * dt
        #update avel and abgle
        self.avel += self.torque/self.momi * dt
        self.angle += self.avel * dt


class Circle(PhysicsObject):
    def __init__(self, radius = 100, color = (255,0,0), width = 0, **kwargs):
        # kwargs = "keyword arguments"
        # ** means pack the unused keyboard arguments into a dictionary 
        # so we can pass it along to the superclass constructor 
        super().__init__(**kwargs)
        # ** here unpacks kwargs into keywrod arguments
        self.radius = radius
        self.color = color
        self.width = width
        self.contact_type = "Circle"


    def draw(self, window):
        pygame.draw.circle(window, self.color, self.pos, self.radius, self.width)

class UniformCircle(Circle):
    def __init__(self, mass=1, pos=(0,0), vel=(0,0), avel=0, density=1, radius = 100, 
                 nstripes = 0, stripe_color = (0,0,0), stripe_width = 1, type="", name="", **kwargs):
        self.pos = pos
        self.vel = vel
        self.avel = avel
        self.nstripes = nstripes
        self.type = type
        self.name = name
        self.stripe_color = stripe_color
        self.stripe_width = stripe_width
        
        # calculate mass and moment of inertia
        # mass = density * area
        mass = density * math.pi * radius**2
        # momi 
        momi = 0.5 * mass * radius**2
        super().__init__(pos=pos, vel=vel, avel=avel, mass=mass, momi=momi, radius = radius)
        
    def draw(self, window):
        super().draw(window)
        for i in range(self.nstripes):
            pygame.draw.line(window, self.stripe_color, self.pos, self.pos + self.radius*Vector2(0,-1).rotate(self.angle + 360*i/self.nstripes), self.stripe_width)
class StripedCircle(Circle):
    def __init__(self, nstripes = 0, stripe_color = (0,0,0), stripe_width = 1, type="", **kwargs):
        self.nstripes = nstripes
        self.type = type
        self.stripe_color = stripe_color
        self.stripe_width = stripe_width
        super().__init__(**kwargs)
    
    def draw(self, window):
        super().draw(window)
        for i in range(self.nstripes):
            pygame.draw.line(window, self.stripe_color, self.pos, self.pos + self.radius*Vector2(0,-1).rotate(self.angle + 360*i/self.nstripes), self.stripe_width)

class Wall(PhysicsObject):
    def __init__(self, point1=(0,0), point2=(0,0), color=(255,255,255), width=1):
        super().__init__(mass=math.inf)
        self.color = color
        self.width = width
        self.set_points(point1, point2)  # this also sets self.pos and self.normal
        self.contact_type = "Wall"

    def draw(self, window):
        pygame.draw.line(window, self.color, self.point1, self.point2, self.width)
        #pygame.draw.line(window, self.color, self.pos, self.pos + 100*self.normal) # normal

    def update(self, dt):
        super().update(dt)
        self.point1 += self.vel * dt
        self.point2 += self.vel * dt

    def set_points(self, point1=None, point2=None):
        if point1 is not None:
            self.point1 = Vector2(point1)
        if point2 is not None:
            self.point2 = Vector2(point2)
        self.pos = (self.point1 + self.point2)/2
        self.update_normal()

    def update_normal(self):
        self.normal = (self.point2 - self.point1).normalize().rotate(90)

class Polygon(PhysicsObject):
    def __init__(self, local_points = [], color = (255,0,0), width = 0, normals_length = 0,**kwargs):
        #make sure all local_points are vetor2
        self.local_points = [Vector2(p) for p in local_points]
        self.local_normals = []
        for i in range(len(self.local_points)):
            self.local_normals.append((self.local_points[i] - self.local_points[i-1]).normalize().rotate(90))
        self.check_convex()
        self.color = color
        self.width = width
        self.normals_length = normals_length
        self.contact_type = "Polygon"
        super().__init__(**kwargs)
        self.update() 

    def check_convex(self):
        if len(self.local_points) > 2:
            n = len(self.local_points)
            convex = True
            for i in range(n):
                d = [(self.local_points[j%n] - self.local_points[i]).dot(self.local_normals[i])
                     for j in range(i+1, i+n-1)]
                if max(d) <= 0:
                    pass
                elif min(d)>=0:
                    self.local_normals[i] *= -1
                else:
                    convex = False
            if not convex:
                print("WARNING! Non-convex polygon defined. Collisions will be incorrect")

    def set(self,pos = None,angle = None):
        super().set(pos, angle)
        self.update()

    def update(self, dt = 0):
        super().update(dt)
        self.points = [p.rotate(self.angle) + self.pos for p in self.local_points]
        self.normals = [n.rotate(self.angle) for n in self.local_normals]


    def draw(self, window):
        pygame.draw.polygon(window, self.color, self.points, self.width)
        if self.normals_length > 0:
            # for normal,point in zip(self.normals, self.points):
            #     pygame.draw.line(window, self.color, point, point + normal * self.normals_length)
            for i, normal in enumerate(self.normals):
                point = (self.points[i] + self.points[i-1])/2
                pygame.draw.line(window,self.color,point,point+normal*self.normals_length)

    def step(self, dt):
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt

        self.angle += dt


class UniformPolygon(Polygon):
    def __init__(self, density=None, local_points=[], pos=[0,0], angle=0, shift=True, mass=None, **kwargs):
        if mass is not None and density is not None:
            raise ValueError("Cannot specify both mass and density.")
        if density is None:
            density = 1
            if mass is None:
                mass = 1 
                
        total_mass = 1
        total_momi = 0
        com_numerator = Vector2(0, 0)

        # Calculate mass, moment of inertia, and center of mass
        # by looping over all "triangles" of the polygon
        for i in range(len(local_points)):
            # define s0 and s1
            s0 = Vector2(local_points[i])
            s1 = Vector2(local_points[i-1])

            # triangle mass
            tri_area = 0.5 * s0.cross(s1)
            
            tri_mass = density * tri_area
            # triangle moment of inertia
            # triangle center of mass
            tri_com = (s0 + s1) / 3

            tri_momi = (tri_mass/6) * (s0 * s0 + s1 * s1 + s1 * s0)

            # add to total mass
            total_mass += tri_mass
            # add to total moment of inertia
            total_momi += tri_momi
            # add to center of mass numerator
            com_numerator += tri_mass * tri_com
            pass
        
        # calculate total center of mass by dividing numerator by denominator (total mass)
        com = com_numerator / total_mass
        
        # if mass is specified, then scale mass and momi
        if mass is not None:
            total_momi *= mass/total_mass
            total_mass = mass

        # Usually we shift local_points origin to center of mass
        if shift:
            # 1. Shift all local_points by com
            local_points = [p - com for p in local_points]
            # 2. Shift pos
            pos = Vector2(pos) + com.rotate(angle)
            # 3. Use parallel axis theorem to correct the moment of inertia
            total_momi -= total_mass * com.magnitude_squared()
                        

        # Then call super().__init__() with those correct values
        super().__init__(mass=abs(total_mass), momi=abs(total_momi), local_points=local_points, pos=pos, angle=angle, **kwargs) 

    

    def draw(self, surface):
        world_points = [self.pos + p.rotate(self.angle) for p in self.local_points]
        pygame.draw.polygon(surface, self.color, world_points)

# Test UniformPolygon
# shape = UniformPolygon(density=0.01, local_points=[[0,0],[20,0],[20,10],[0,10]])
# print(f"Check mass: {shape.mass} = {0.01*10*20}")  # check mass
# print(f"Check momi: {shape.momi} = {shape.mass/12*(10**2+20**2)}")  # check moment of inertia
# print(shape.local_points) # check if rectangle is centered (checks center of mass)
# print([[-10,-5],[10,-5],[10,5],[-10,5]])  