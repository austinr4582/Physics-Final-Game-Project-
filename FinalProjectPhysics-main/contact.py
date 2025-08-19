from pygame.math import Vector2
from physics_objects import *

# Returns a new contact object of the correct subtype
# This function has been done for you.
def generate(a, b, **kwargs):
    if b.contact_type < a.contact_type:
        a, b = b, a
    # This calls the class of the appropriate name based on the two contact types.
    return globals()[f"{a.contact_type}_{b.contact_type}"](a, b, **kwargs)
    
# Generic contact class, to be overridden by specific scenarios
class Contact():
    def __init__(self, a, b, resolve=False, **kwargs):
        self.a = a
        self.b = b
        self.kwargs = kwargs
        self.update()
        self.bool = self.overlap > 0
        if resolve:
            self.bool = self.resolve(update=False)

    def __bool__(self):
        return self.bool

    def update(self):
        self.overlap = 0
        self.normal = Vector2(0, 0)

    def resolve(self, restitution=None, rebound=None, friction=None, update=True):
        if update:
            self.update()

        # VALUE ASSIGNMENTS
        restitution = restitution if restitution is not None else self.kwargs.get("restitution", 0)
        rebound = rebound if rebound is not None else self.kwargs.get("rebound", 0)
        friction = friction if friction is not None else self.kwargs.get("friction", 0)

        # CHECK FOR ANY OBJECT OVERLAPS
        if self.overlap > 0:
            
            # VARIABLES
            a: PhysicsObject = self.a
            b: PhysicsObject = self.b
            normal: Vector2 = self.normal
            overlap: float = self.overlap

            # RESOLVE OVERLAP
            m = 1/(1/self.a.mass + 1/self.b.mass)
            if a.mass != 0:
                self.a.set(pos=self.a.pos + m/self.a.mass*self.overlap*self.normal)
            if b.mass != 0:
                self.b.set(pos=self.b.pos - m/self.b.mass*self.overlap*self.normal)
                                               
            point = self.point()
            
            # CALCULATE sa, va'
            sa = point - a.pos
            vaprime = a.vel + math.radians(a.avel) * sa.rotate(90)
            
            # CALCULATE SB, vb'
            sb = point - b.pos
            vbprime = b.vel + math.radians(b.avel) * sb.rotate(90)
            
            # CALCULATE v from va' and vb' and calculate vdotn
            v = vaprime - vbprime       
            vdotn = v.dot(normal)
                  
            # RESOLVE THE VDOTN FUNCTION
            if vdotn < 0:
                
                # Calculate Jn
                Jn = -(1 + restitution) * m * vdotn + (m * rebound)
                
                # (1) Calculate tangent vector (t)
                    # rotate normal by 90
                t = normal.rotate(90)
                
                    # check to see if tangent vector * t > 0
                if v * t > 0:
                    t = -t
                
                # (2) Calculate Jf
                vdotf = v.dot(t)
                Jf = -m * vdotf
                
                # (3) Check if Static Friction can apply Jf or Kinetic Friction needed
                # If there is Static Friction, Correct for creep
                max_static_friction = friction * Jn
                
                if Jf <= max_static_friction:
                    # STATIC FRICTION WINS      
                    # Apply positional correction for creep
                    
                    correction = (vdotf / vdotn) * overlap
                    if a.mass != 0:
                        a.pos += (m / a.mass) * correction * t
                    if b.mass != 0:
                        b.pos -= (m / b.mass) * correction * t
                
                else:
                    #KINETIC FRICTION WINS - PERFORM CORRECTIONS
                    kinetic_friction_coefficient = friction
                    Jf = kinetic_friction_coefficient * Jn
                    
                # (4) LINEAR IMPULSE CALCULATION AND APPLICATION
                impulse_linear_total = (Jn * normal) + (Jf * t)
                a.impulse(impulse_linear_total, point)
                b.impulse(-impulse_linear_total, point)          
                                
            return True

        return False

class Circle_Circle(Contact):
    def update(self): 
        # VARIABLES
        a:Circle = self.a
        b:Circle = self.b
        
        # SET UP
        r = Vector2(a.pos - b.pos)
        self.overlap = a.radius + b.radius - a.pos.distance_to(b.pos)

        # CHECK IF MAGNITUDE SQUARED IS BASICALLY 0
        # IF YES - SET STATIC DISPLACEMENT
        # IF NO  - UPDATE NORMAL
        if r.magnitude_squared() < 1e-3:
            r = Vector2(1,0)
            self.normal = r.normalize()
        else:
            self.normal = r.normalize()
    
    def point(self):
        circle : Circle = self.a
        return circle.pos - circle.radius * self.normal

class Circle_Wall(Contact):
    def update(self):
        # VARIABLES
        circle: Circle = self.a
        wall:Wall = self.b
        
        # SET UP DISPLACEMENT
        r = circle.pos - wall.pos
        
        # CALCULATE THE OVERLAP
        self.overlap = circle.radius - r.dot(wall.normal)
        
        # ASSIGN THE NORMAL TO THE WALL NORMAL
        self.normal = wall.normal
        
    def point(self):
        circle : Circle = self.a
        return circle.pos - circle.radius * self.normal

class Circle_Polygon(Contact):
    def update(self):
        circle: Circle = self.a
        polygon: Polygon = self.b

        self.overlap = math.inf
        self.normal = Vector2(0,0)

        # ITERATE THROUGH EACH POINT IN POLYGON
        for i, (point, normal) in enumerate(zip(polygon.points, polygon.normals)):
            
            # GENERATE CIRCLES AT EACH POINT
            overlap = circle.radius - (circle.pos - point) * normal

            # COMPARE THE OVERLAPS
            if overlap < self.overlap:
                self.overlap = overlap
                self.normal = normal
                self.index = i
        
        # IF THE OVERLAP IS IN BETWEEN THE CIRCLE AND NO CONTACT - RUN OVERLAP
        if self.overlap > 0:
            
            # SET UP POINTS
            point1 = polygon.points[self.index]
            point2 = polygon.points[self.index - 1]
            
            # DETERMINE "S" AND "R" VALUES
            s = point1 - point2
            r = circle.pos - point1
            
            # CHECK OVERLAP
            # IF POSITIVE
            if r * s > 0:
                self.overlap = circle.radius - r.magnitude()
                self.normal = r.normalize()
            
            # IF NEGATIVE
            else:
                r = circle.pos - point2
                s = -s
                
                # FLIP SIGN AND REASSIGN
                if r * s > 0:
                    self.overlap = circle.radius - r.magnitude()
                    self.normal = r.normalize()
                                     
    def point(self):
        circle : Circle = self.a
        return circle.pos - circle.radius * self.normal
    
class Polygon_Wall(Contact):
    def update(self):
        polygon: Polygon = self.a
        wall   : Wall    = self.b

        # SET VALUES
        self.overlap = -math.inf
              
        # CHECK EACH POINT IN THE POLYGON TO SEE IF IT OVERLAPS WALL
        for i in range(len(polygon.points)):
            
            # CALCULATE OVERLAP
            overlap = -(polygon.points[i] - wall.pos).dot(wall.normal)
            
            # CALCULATE THE OVERLAP FOR EACH POINT AT OF THE POLYGON TO KEEP MAX OVERLAP
            if overlap > self.overlap:
                self.overlap = overlap         ## SELF.OVERLAP = OVERLAP
                self.normal  = wall.normal     ## SELF.NORMAL = WALL NORMAL
                self.index   = i               ## SAVE INDEX OF THE MOST OVERLAPPED POINT AS SELF.INDEX
                  
    def point(self):
        polygon : Polygon = self.a
        return polygon.points[self.index] ## POINT OF CONTACT IS POLYGON.POINTS[SELF.INDEX]
    
class Polygon_Polygon(Contact):
    def update(self):
        polygon_a : Polygon = self.a
        polygon_b : Polygon = self.b

        # SET VALUES
        self.overlap = math.inf
        
        # TURN "B" INTO WALL
        for pos_b, normal_b in zip(polygon_b.points, polygon_b.normals):
            
            wall_overlap = -math.inf # WE'LL BE REPLACING THIS VARIABLE AS WE ENTER THE LOOP 
            
            for j, point_a in enumerate(polygon_a.points): # USE "A"s POINTS
                
                # OVERLAP CALCULATION BETWEEN POINT AND "B" WALL
                overlap = -(point_a - pos_b).dot(normal_b)
                
                # CHECK OVERLAP > SELF OVERLAP
                if overlap > wall_overlap:
                    wall_overlap = overlap
                    index = j
                    
            # CHECK FOR OVERLAP AFTER LOOP TO MAKE SURE SELF OVERLAP IS BIGGER THAN WALL OVERLAP        
            # IF WALL OVERLAP < SELF OVERLAP
            if wall_overlap < self.overlap:
                self.overlap = wall_overlap
                self.normal  = normal_b  ## SELF.NORMAL = "B" WALL NORMAL
                self.index = index
                self.polygon = polygon_a
        
        # TURN "A" INTO WALL
        for pos_a, normal_a in zip(polygon_a.points, polygon_a.normals):    # USE "A"s NORMALS       
            wall_overlap = -math.inf
            for j, point_b in enumerate(polygon_b.points): # USE "B"s POINTS
                
                # OVERLAP CALCULATION BETWEEN POINT AND "A" WALL
                overlap = -(point_b - pos_a).dot(normal_a)
                
                # CHECK OVERLAP > SELF OVERLAP
                if overlap > wall_overlap:
                    wall_overlap = overlap
                    index = j
                    
            # CHECK FOR OVERLAP AFTER LOOP TO MAKE SURE SELF OVERLAP IS BIGGER THAN WALL OVERLAP        
            # IF WALL OVERLAP < SELF OVERLAP
            if wall_overlap < self.overlap:
                self.overlap = wall_overlap
                self.normal  = -normal_a  ## SELF.NORMAL = -NORMAL_A
                self.index   = index
                self.polygon = polygon_b 
    
    def point(self):
        polygon : Polygon = self.polygon
        return polygon.points[self.index] ## POINT OF CONTACT IS POLYGON.POINTS[SELF.INDEX]

class Wall_Wall(Contact):
    def update(self):
        wall_1 : Wall = self.a
        wall_2 : Wall = self.b
        pass