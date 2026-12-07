# Algorithm Basics
Core data structures and algorithms, from arrays to shortest paths.

## Arrays
A sequence of elements in memory, accessed by index.
importance: 5
Q: How long does it take to read an array element by index?
A: O(1)
K: constant, o1
Q(mc): What is expensive to do in the middle of an array?
- reading an element
- *inserting an element and shifting the rest
- getting the length
Q(self): How is an array different from a linked list?
A: An array stores elements side by side and reads by index in O(1). A list stores nodes with links and reads in O(n).

## Complexity O(n)
How the running time of an algorithm grows with the input size.
importance: 5
Q: What is the complexity of linear search in an array of n elements?
A: O(n)
K: linear, on
Q(mc): Which complexity grows slowest for large n?
- O(n^2)
- O(n)
- *O(log n)
- O(2^n)
Q(self): Why does Big-O ignore constants and smaller terms?
A: We care about growth for large n, and constants and smaller terms barely affect it.

## Recursion
A function that calls itself on a smaller version of the problem.
importance: 4
Q: What is the condition that stops a recursion called?
A: base case
K: base
Q(mc): What happens if a recursion has no base case?
- the function returns zero
- *the call stack overflows
- the program runs faster
Q(self): Write the recursive definition of factorial.
A: n! = n * (n-1)!, with 0! = 1

## Stack and queue
Two data structures: LIFO (stack) and FIFO (queue).
importance: 4
requires: Arrays
Q: Which principle does a stack follow, LIFO or FIFO?
A: LIFO
K: lifo
Q(mc): Which structure returns the element added first?
- stack
- *queue
- heap
Q(self): Where do real programs use a stack?
A: The function call stack, undo history, bracket matching.

## Sorting
Putting elements in order: bubble, selection, merge, quick sort.
importance: 4
requires: Arrays, Complexity O(n)
Q: What is the average complexity of quick sort?
A: O(n log n)
K: n, log
Q(mc): Which sort guarantees O(n log n) in the worst case?
- bubble sort
- quick sort
- *merge sort
- insertion sort
Q(self): What does a stable sort mean?
A: Equal elements keep their original relative order.

## Binary search
Searching a sorted array by halving the range.
importance: 4
requires: Arrays, Sorting
Q: What is the running time of binary search?
A: O(log n)
K: log
Q(mc): What does binary search require?
- a small array
- *a sorted array
- all elements distinct
Q(self): How many steps does it take to search 1024 elements?
A: About 10, because 2 to the power of 10 is 1024.

## Hash tables
A structure that finds a value by key using a hash function.
importance: 4
requires: Arrays, Complexity O(n)
Q: What is it called when two different keys give the same hash?
A: collision
K: collision
Q(mc): What is the average time to look up a key in a hash table?
- O(n)
- O(log n)
- *O(1)
Q(self): How can collisions be resolved?
A: With chaining (a list in each slot) or open addressing (probe for a free slot).

## Trees
A hierarchy of nodes with no cycles.
importance: 4
requires: Recursion
Q: What is the top node of a tree called?
A: root
K: root
Q(mc): How many children can a binary tree node have at most?
- 1
- *2
- 3
Q(self): Why are many tree operations easy to write recursively?
A: A subtree is a tree too, so the task reduces to the subtrees.

## Graphs
Vertices and the edges between them: maps, networks, dependencies.
importance: 5
requires: Arrays, Trees
Q: What is a graph with directed edges called?
A: directed
K: directed
Q(mc): Which of these is a way to store a graph?
- *adjacency list
- hash chain
- segment tree
Q(self): How is a tree different from a general graph?
A: A tree is connected and has no cycles. A graph can have cycles and be disconnected.

## BFS
Breadth-first search: visit a graph layer by layer, nearest vertices first.
importance: 4
requires: Graphs, Stack and queue
Q: Which data structure does BFS need?
A: queue
K: queue
Q(mc): What does BFS find in an unweighted graph?
- *the shortest path by number of edges
- the minimum spanning tree
- strongly connected components
Q(self): What is the complexity of BFS?
A: O(V + E), where V is the number of vertices and E the number of edges.

## DFS
Depth-first search: go as deep as possible, then backtrack.
importance: 4
requires: Graphs, Recursion, Stack and queue
Q: Which structure does DFS use, explicitly or through recursion?
A: stack
K: stack
Q(mc): What is DFS used for?
- shortest paths in a weighted graph
- *finding cycles and topological sort
- sorting an array
Q(self): What do the colours white, grey and black mean in DFS?
A: White is not visited, grey is on the current path, black is fully processed.

## Greedy algorithms
At each step pick the locally best option, hoping for a best overall result.
importance: 3
requires: Sorting
Q: What is choosing the best option right now, without going back, called?
A: greedy choice
K: greedy
Q(mc): For which problem does a greedy algorithm give the optimal answer?
- knapsack with indivisible items
- *choosing the most non-overlapping intervals
- travelling salesman
Q(self): Why is a greedy algorithm not always optimal?
A: A locally best step can block the globally best solution.

## Dynamic programming
Split a problem into overlapping subproblems and remember their results.
importance: 5
requires: Recursion, Hash tables
Q: What is remembering already computed subproblem results called?
A: memoization
K: memoization
Q(mc): What is the complexity of Fibonacci with memoization?
- O(2^n)
- *O(n)
- O(log n)
Q(self): Which two properties must a problem have for dynamic programming?
A: Overlapping subproblems and optimal substructure.

## Dijkstra's algorithm
Shortest paths from one vertex in a graph with non-negative weights.
importance: 3
requires: BFS, Greedy algorithms
Q: Which data structure speeds up Dijkstra's algorithm?
A: priority queue
K: priority, queue
Q(mc): What is not allowed in a graph for Dijkstra's algorithm?
- cycles
- *edges with negative weight
- directed edges
Q(self): What is the main idea of Dijkstra's algorithm?
A: Greedily take the vertex with the smallest known distance and update its neighbours.

## Topological sort
An order of the vertices of a directed acyclic graph where all dependencies come first.
importance: 3
requires: DFS, Stack and queue
Q: For which graphs does a topological order exist?
A: directed acyclic graph
K: acyclic
Q(mc): What does a cycle mean for topological sort?
- the order is unique
- *no order exists
- the order is reversed
Q(self): How does Kahn's algorithm work?
A: Take vertices with no incoming edges, remove them, and repeat.
