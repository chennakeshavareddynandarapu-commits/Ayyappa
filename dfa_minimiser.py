import copy

class DFA:
    def __init__(self, states, alphabet, transitions, initial_state, final_states):
        self.states = states             # List of state names (strings)
        self.alphabet = alphabet         # List of symbols (strings)
        self.transitions = transitions   # Dict: {state: {symbol: target_state}}
        self.initial_state = initial_state
        self.final_states = set(final_states)
        self.current_state = initial_state

    def transition(self, symbol):
        if self.current_state in self.transitions and symbol in self.transitions[self.current_state]:
            self.current_state = self.transitions[self.current_state][symbol]
            return self.current_state
        return None

    def reset(self):
        self.current_state = self.initial_state

    def minimize(self):
        """
        Implementation of Partition Refinement algorithm (Moore's Algorithm)
        Returns: A new minimized DFA and the steps (list of partitions)
        """
        # Step 0: Remove unreachable states (optional but good practice)
        reachable = {self.initial_state}
        queue = [self.initial_state]
        while queue:
            s = queue.pop(0)
            for symbol in self.alphabet:
                target = self.transitions.get(s, {}).get(symbol)
                if target and target not in reachable:
                    reachable.add(target)
                    queue.append(target)
        
        reachable_states = sorted(list(reachable))
        
        # Step 1: Initial partition (final states vs non-final states)
        non_final = [s for s in reachable_states if s not in self.final_states]
        final = [s for s in reachable_states if s in self.final_states]
        
        partition = []
        if non_final: partition.append(tuple(non_final))
        if final: partition.append(tuple(final))
        
        steps = [copy.deepcopy(partition)]
        
        while True:
            new_partition = []
            for group in partition:
                # Divide the group based on transitions
                subgoups = {}
                for s in group:
                    # Characterize s by its transitions into current partition groups
                    signature = []
                    for symbol in self.alphabet:
                        target = self.transitions.get(s, {}).get(symbol)
                        target_group_idx = -1
                        if target:
                            for i, g in enumerate(partition):
                                if target in g:
                                    target_group_idx = i
                                    break
                        signature.append(target_group_idx)
                    
                    signature = tuple(signature)
                    if signature not in subgoups:
                        subgoups[signature] = []
                    subgoups[signature].append(s)
                
                for sg in subgoups.values():
                    new_partition.append(tuple(sg))
            
            new_partition.sort()
            if new_partition == partition:
                break
            partition = new_partition
            steps.append(copy.deepcopy(partition))

        # Build minimized DFA
        state_map = {}
        for i, group in enumerate(partition):
            name = "+".join(sorted(group))
            for s in group:
                state_map[s] = name
        
        min_states = sorted(list(set(state_map.values())))
        min_initial = state_map[self.initial_state]
        min_final = sorted(list(set(state_map[s] for s in self.final_states if s in state_map)))
        
        min_transitions = {}
        for group in partition:
            s_rep = group[0]
            name = state_map[s_rep]
            min_transitions[name] = {}
            for symbol in self.alphabet:
                target = self.transitions.get(s_rep, {}).get(symbol)
                if target:
                    min_transitions[name][symbol] = state_map[target]

        minified_dfa = DFA(min_states, self.alphabet, min_transitions, min_initial, min_final)
        return minified_dfa, steps, state_map

if __name__ == "__main__":
    # Test DFA Minimizer
    states = ["A", "B", "C", "D", "E"]
    alphabet = ["0", "1"]
    transitions = {
        "A": {"0": "B", "1": "C"},
        "B": {"0": "B", "1": "D"},
        "C": {"0": "B", "1": "C"},
        "D": {"0": "B", "1": "E"},
        "E": {"0": "B", "1": "C"}
    }
    initial = "A"
    final = ["E"]
    
    dfa = DFA(states, alphabet, transitions, initial, final)
    minified, steps, mapping = dfa.minimize()
    print(f"Minimized States: {minified.states}")
    print(f"Steps: {steps}")
