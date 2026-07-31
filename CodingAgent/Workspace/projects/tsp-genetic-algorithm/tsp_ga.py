import random
import math
from typing import List, Tuple


class City:
    """Represents a city with 2D coordinates."""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
    
    def distance_to(self, other: 'City') -> float:
        """Calculate Euclidean distance to another city."""
        return math.hypot(self.x - other.x, self.y - other.y)
    
    def __repr__(self) -> str:
        return f"City({self.x:.2f}, {self.y:.2f})"


class DNA:
    """Represents a route (permutation of cities) with genetic operators."""
    
    def __init__(self, cities: List[City], route: List[int] = None):
        self.cities = cities
        self.num_cities = len(cities)
        if route is None:
            self.route = list(range(self.num_cities))
            random.shuffle(self.route)
        else:
            self.route = route[:]
        self._fitness = None
        self._distance = None
    
    def calculate_distance(self) -> float:
        """Calculate total distance of the route."""
        if self._distance is not None:
            return self._distance
        
        total = 0.0
        for i in range(self.num_cities):
            city_a = self.cities[self.route[i]]
            city_b = self.cities[self.route[(i + 1) % self.num_cities]]
            total += city_a.distance_to(city_b)
        self._distance = total
        return total
    
    def fitness(self) -> float:
        """Fitness is inverse of distance (higher is better)."""
        if self._fitness is not None:
            return self._fitness
        distance = self.calculate_distance()
        self._fitness = 1.0 / distance if distance > 0 else float('inf')
        return self._fitness
    
    def crossover(self, partner: 'DNA') -> 'DNA':
        """Ordered crossover (OX1) - preserves relative order of cities."""
        size = self.num_cities
        start, end = sorted(random.sample(range(size), 2))
        
        child_route = [-1] * size
        child_route[start:end] = self.route[start:end]
        
        partner_idx = end
        for i in range(size):
            city = partner.route[(partner_idx + i) % size]
            if city not in child_route:
                for j in range(size):
                    if child_route[j] == -1:
                        child_route[j] = city
                        break
        
        return DNA(self.cities, child_route)
    
    def mutate(self, mutation_rate: float = 0.02) -> None:
        """Swap mutation - randomly swap two cities in the route."""
        if random.random() < mutation_rate:
            i, j = random.sample(range(self.num_cities), 2)
            self.route[i], self.route[j] = self.route[j], self.route[i]
            self._fitness = None
            self._distance = None
    
    def __repr__(self) -> str:
        return f"DNA(distance={self.calculate_distance():.2f})"


class Population:
    """Manages a population of DNA routes with selection and reproduction."""
    
    def __init__(self, cities: List[City], pop_size: int, mutation_rate: float = 0.02):
        self.cities = cities
        self.pop_size = pop_size
        self.mutation_rate = mutation_rate
        self.population: List[DNA] = [DNA(cities) for _ in range(pop_size)]
        self.generation = 0
        self.best_distance_history: List[float] = []
    
    def evaluate(self) -> None:
        """Calculate fitness for all individuals."""
        for dna in self.population:
            dna.fitness()
    
    def natural_selection(self) -> List[DNA]:
        """Create mating pool using fitness-proportionate selection."""
        self.evaluate()
        max_fitness = max(dna.fitness() for dna in self.population)
        
        mating_pool = []
        for dna in self.population:
            n = int((dna.fitness() / max_fitness) * 100) if max_fitness > 0 else 0
            mating_pool.extend([dna] * max(1, n))
        
        return mating_pool
    
    def generate_new_population(self) -> None:
        """Create next generation through crossover and mutation."""
        mating_pool = self.natural_selection()
        new_population = []
        
        for _ in range(self.pop_size):
            parent_a = random.choice(mating_pool)
            parent_b = random.choice(mating_pool)
            child = parent_a.crossover(parent_b)
            child.mutate(self.mutation_rate)
            new_population.append(child)
        
        self.population = new_population
        self.generation += 1
    
    def get_best(self) -> DNA:
        """Return the fittest individual in the population."""
        return min(self.population, key=lambda dna: dna.calculate_distance())
    
    def get_best_distance(self) -> float:
        """Return the distance of the best route."""
        return self.get_best().calculate_distance()
    
    def run_generation(self) -> float:
        """Run one generation and return best distance."""
        self.generate_new_population()
        best_dist = self.get_best_distance()
        self.best_distance_history.append(best_dist)
        return best_dist


def generate_random_cities(num_cities: int, width: float = 1000, height: float = 1000) -> List[City]:
    """Generate random 2D city coordinates."""
    random.seed(42)
    return [City(random.uniform(0, width), random.uniform(0, height)) for _ in range(num_cities)]


def main():
    NUM_CITIES = 15
    POP_SIZE = 200
    MUTATION_RATE = 0.02
    GENERATIONS = 500
    
    print(f"Generating {NUM_CITIES} random cities...")
    cities = generate_random_cities(NUM_CITIES)
    
    print(f"Initializing population of {POP_SIZE}...")
    population = Population(cities, POP_SIZE, MUTATION_RATE)
    
    print("Evaluating initial population (Generation 0)...")
    population.evaluate()
    first_gen_best = population.get_best_distance()
    print(f"Generation 0 best distance: {first_gen_best:.2f}")
    
    print(f"\nRunning {GENERATIONS} generations...")
    for gen in range(1, GENERATIONS + 1):
        best_dist = population.run_generation()
        if gen % 50 == 0:
            print(f"  Generation {gen}: best distance = {best_dist:.2f}")
    
    final_gen_best = population.get_best_distance()
    
    print("\n" + "=" * 50)
    print("RESULTS")
    print("=" * 50)
    print(f"Generation 0 best distance:  {first_gen_best:.2f}")
    print(f"Generation {GENERATIONS} best distance: {final_gen_best:.2f}")
    print(f"Improvement:                 {first_gen_best - final_gen_best:.2f} ({(1 - final_gen_best/first_gen_best)*100:.1f}%)")
    print("=" * 50)
    
    best_route = population.get_best()
    print(f"\nBest route (city indices): {best_route.route}")
    print(f"Best route distance: {best_route.calculate_distance():.2f}")


if __name__ == "__main__":
    main()