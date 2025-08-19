from physics_objects import *
import contact

## COLLISION FUNCTION
def contact_check(a: PhysicsObject, b: PhysicsObject):
    c = (contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5))
    if c:
        return True
    else:
        return False

def contact_no_check(a: PhysicsObject, b: PhysicsObject):
    return (contact.generate(a, b, resolve=True, restitution=1.0, friction=0.5))

def no_contact_check(a: PhysicsObject, b: PhysicsObject):
    c = (contact.generate(a, b, resolve=False, restitution=1.0, friction=0.5))
    if c:
        return True
    else:
        return False

def no_collision(a: PhysicsObject, b: PhysicsObject):
    return False

def bounce_collision(a: PhysicsObject, b: PhysicsObject):
    """
    Handles collision between a Marble and a Bounce object.
    The restitution is set to a specific value to create the bounce effect.
    """
    c = contact.generate(a, b, resolve=True, restitution=0.7, friction=0.5)  
    if c:
        return True  
    else:
        return False

## COLLISION DICTIONARY
## MAKE SURE IT'S IN ALPHABETICAL ORDER OR THE COLLISION WILL NOT WORK
collision_handler = {
    ("Marble", "Marble"): no_collision,
    ("Marble", "Wall"): no_collision,
    ("Marble", "Bounce"): bounce_collision,
}

# SORTS COLLISIONS IN ALPHABETICAL ORDER FOR LESS REDUNDANCY
def get_collision_handler(type1: str, type2: str):
    sorted_types = tuple(sorted((type1, type2)))
    return collision_handler.get(sorted_types, no_collision)  # Default to no_collision if not found
