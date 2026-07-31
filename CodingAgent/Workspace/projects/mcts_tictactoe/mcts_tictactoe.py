import random
import math
from typing import List, Optional, Tuple


class TicTacToeBoard:
    """Represents a Tic-Tac-Toe board state."""
    
    def __init__(self, board: Optional[List[str]] = None):
        if board is None:
            self.board = [' '] * 9
        else:
            self.board = board.copy()
    
    def copy(self) -> 'TicTacToeBoard':
        return TicTacToeBoard(self.board)
    
    def get_valid_moves(self) -> List[int]:
        return [i for i, cell in enumerate(self.board) if cell == ' ']
    
    def make_move(self, position: int, player: str) -> 'TicTacToeBoard':
        new_board = self.copy()
        new_board.board[position] = player
        return new_board
    
    def check_winner(self) -> Optional[str]:
        winning_combinations = [
            [0, 1, 2], [3, 4, 5], [6, 7, 8],  # rows
            [0, 3, 6], [1, 4, 7], [2, 5, 8],  # columns
            [0, 4, 8], [2, 4, 6]              # diagonals
        ]
        
        for combo in winning_combinations:
            a, b, c = combo
            if self.board[a] != ' ' and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        return None
    
    def is_full(self) -> bool:
        return ' ' not in self.board
    
    def is_terminal(self) -> bool:
        return self.check_winner() is not None or self.is_full()
    
    def get_result(self, player: str) -> float:
        """Returns 1.0 if player wins, 0.0 if draw, -1.0 if player loses."""
        winner = self.check_winner()
        if winner is None:
            return 0.0
        return 1.0 if winner == player else -1.0
    
    def __str__(self) -> str:
        lines = []
        for i in range(3):
            row = ' | '.join(self.board[i*3:(i+1)*3])
            lines.append(f' {row} ')
            if i < 2:
                lines.append('---+---+---')
        return '\n'.join(lines)


class MCTSNode:
    """Node in the Monte Carlo Tree Search."""
    
    def __init__(self, board: TicTacToeBoard, player: str, parent: Optional['MCTSNode'] = None, move: Optional[int] = None):
        self.board = board
        self.player = player  # Player who just moved to reach this state
        self.parent = parent
        self.move = move      # Move that led to this state
        self.children: List['MCTSNode'] = []
        self.visits = 0
        self.wins = 0.0
        self.untried_moves = board.get_valid_moves()
    
    def ucb1(self, exploration_constant: float = 1.414) -> float:
        """Calculate UCB1 value for this node."""
        if self.visits == 0:
            return float('inf')
        exploitation = self.wins / self.visits
        exploration = exploration_constant * math.sqrt(math.log(self.parent.visits) / self.visits)
        return exploitation + exploration
    
    def select_child(self, exploration_constant: float = 1.414) -> 'MCTSNode':
        """Select the best child using UCB1."""
        return max(self.children, key=lambda c: c.ucb1(exploration_constant))
    
    def expand(self) -> 'MCTSNode':
        """Expand by creating a child node for an untried move."""
        move = self.untried_moves.pop()
        next_player = 'O' if self.player == 'X' else 'X'
        new_board = self.board.make_move(move, self.player)
        child = MCTSNode(new_board, next_player, parent=self, move=move)
        self.children.append(child)
        return child
    
    def simulate(self) -> float:
        """Run a random playout from this node's board state."""
        current_board = self.board.copy()
        current_player = self.player
        
        while not current_board.is_terminal():
            valid_moves = current_board.get_valid_moves()
            move = random.choice(valid_moves)
            current_board = current_board.make_move(move, current_player)
            current_player = 'O' if current_player == 'X' else 'X'
        
        # Return result from the perspective of the player who made the move to reach this node
        return current_board.get_result(self.player)
    
    def backpropagate(self, result: float):
        """Update statistics up the tree."""
        self.visits += 1
        self.wins += result
        if self.parent:
            self.parent.backpropagate(-result)  # Negate for opponent's perspective


class MCTS:
    """Monte Carlo Tree Search for Tic-Tac-Toe."""
    
    def __init__(self, simulations: int = 5000, exploration_constant: float = 1.414):
        self.simulations = simulations
        self.exploration_constant = exploration_constant
    
    def search(self, root_board: TicTacToeBoard, root_player: str) -> int:
        """Run MCTS and return the best move."""
        root = MCTSNode(root_board, root_player)
        
        for _ in range(self.simulations):
            node = root
            
            # Selection
            while node.untried_moves == [] and node.children != []:
                node = node.select_child(self.exploration_constant)
            
            # Expansion
            if node.untried_moves != []:
                node = node.expand()
            
            # Simulation
            result = node.simulate()
            
            # Backpropagation
            node.backpropagate(result)
        
        # Return the move with the most visits
        best_child = max(root.children, key=lambda c: c.visits)
        return best_child.move


def play_random_move(board: TicTacToeBoard, player: str) -> Tuple[TicTacToeBoard, int]:
    """Make a random valid move for the given player. Returns (new_board, move)."""
    valid_moves = board.get_valid_moves()
    move = random.choice(valid_moves)
    new_board = board.make_move(move, player)
    return new_board, move


def main():
    print("MCTS Tic-Tac-Toe: MCTS (X) vs Random (O)")
    print("5000 simulations per move\n")
    
    board = TicTacToeBoard()
    current_player = 'X'  # MCTS plays X
    mcts = MCTS(simulations=5000)
    turn = 1
    
    while not board.is_terminal():
        print(f"=== Turn {turn} ===")
        print(f"Player {current_player}'s turn:")
        print(board)
        print()
        
        if current_player == 'X':
            # MCTS player
            move = mcts.search(board, 'X')
            board = board.make_move(move, 'X')
            print(f"MCTS chooses position {move}")
        else:
            # Random player
            board, move = play_random_move(board, 'O')
            print(f"Random chooses position {move}")
        
        turn += 1
        current_player = 'O' if current_player == 'X' else 'X'
    
    # Game over
    print("=== Final Board ===")
    print(board)
    print()
    
    winner = board.check_winner()
    if winner:
        print(f"Player {winner} wins!")
    else:
        print("It's a draw!")


if __name__ == "__main__":
    main()