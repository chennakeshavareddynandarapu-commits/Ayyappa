import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.animation as animation

class DFAVisualizer:
    def __init__(self, dfa_instance):
        self.dfa = dfa_instance
        self.G = nx.DiGraph()
        self.pos = {}
        self.figure, self.ax = plt.subplots(figsize=(8, 6))
        self.canvas = FigureCanvas(self.figure)
        self.update_graph()

    def update_graph(self):
        self.G.clear()
        
        # Add nodes with attributes (initial, final, current)
        for state in self.dfa.states:
            color = "#f39c12" # Default: Amber
            if state == self.dfa.current_state:
                color = "#e74c3c" # Current: Red
            elif state == self.dfa.initial_state:
                color = "#3498db" # Initial: Blue
            elif state in self.dfa.final_states:
                color = "#2ecc71" # Final: Green
            
            self.G.add_node(state, color=color)

        # Add edges (transitions)
        # Consolidate multiple transitions between same states
        edges = {}
        for src, targets in self.dfa.transitions.items():
            for symbol, dest in targets.items():
                if (src, dest) not in edges:
                    edges[(src, dest)] = symbol
                else:
                    edges[(src, dest)] += f", {symbol}"

        for (src, dest), label in edges.items():
            self.G.add_edge(src, dest, label=label)

        # Recompute layout only if necessary
        if not self.pos:
            self.pos = nx.spring_layout(self.G, k=1.0, iterations=50)

    def draw(self, current_state=None):
        if current_state:
            self.dfa.current_state = current_state
        
        self.ax.clear()
        self.update_graph()
        
        node_colors = [self.G.nodes[n]['color'] for n in self.G.nodes()]
        
        # Draw Nodes
        nx.draw_networkx_nodes(self.G, self.pos, ax=self.ax, node_color=node_colors, node_size=2000, alpha=0.9)
        nx.draw_networkx_labels(self.G, self.pos, ax=self.ax, font_size=12, font_family="sans-serif", font_weight='bold')

        # Draw Edges
        nx.draw_networkx_edges(self.G, self.pos, ax=self.ax, edge_color='#bdc3c7', arrowsize=20, connectionstyle='arc3,rad=0.1')
        
        # Draw Edge Labels
        edge_labels = nx.get_edge_attributes(self.G, 'label')
        nx.draw_networkx_edge_labels(self.G, self.pos, ax=self.ax, edge_labels=edge_labels, font_size=10)

        self.ax.set_title("DFA State Transition Map", fontsize=16, fontweight='bold', color='#2c3e50')
        self.ax.axis('off')
        self.canvas.draw()

    def get_canvas(self):
        return self.canvas
