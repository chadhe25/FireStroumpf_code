"""Paquetage ``chemin`` : calcul de trajectoires (A*, Dijkstra)."""
from .algorithme import AlgorithmeChemin
from .astar import AStar
from .chemin import Chemin
from .dijkstra import Dijkstra

ALGORITHMES = {"astar": AStar, "a*": AStar, "dijkstra": Dijkstra}

__all__ = ["ALGORITHMES", "AStar", "AlgorithmeChemin", "Chemin", "Dijkstra"]
