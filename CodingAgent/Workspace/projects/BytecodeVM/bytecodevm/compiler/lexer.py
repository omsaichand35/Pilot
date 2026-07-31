"""
Lexical analyzer for the BytecodeVM custom language.

Converts source text into a stream of tokens for the parser.
Supports keywords, identifiers, numbers, operators, and punctuation.
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Optional
import re


class TokenType(Enum):
    """Token types for the custom language."""
    # End of file
    EOF = auto()
    
    # Keywords
    FN = auto()          # fn
    LET = auto()         # let
    IF = auto()          # if
    ELSE = auto()        # else
    WHILE = auto()       # while
    RETURN = auto()      # return
    PRINT = auto()       # print
    
    # Literals
    IDENTIFIER = auto()  # variable/function names
    NUMBER = auto()      # numeric literals (int/float)
    
    # Operators
    PLUS = auto()        # +
    MINUS = auto()       # -
    STAR = auto()        # *
    SLASH = auto()       # /
    
    # Comparison operators
    EQ_EQ = auto()       # ==
    NOT_EQ = auto()      # !=
    LT = auto()          # <
    GT = auto()          # >
    LE = auto()          # <=
    GE = auto()          # >=
    
    # Assignment
    ASSIGN = auto()      # =
    
    # Punctuation
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    LBRACE = auto()      # {
    RBRACE = auto()      # }
    COMMA = auto()       # ,
    SEMICOLON = auto()   # ;
    
    # Special
    NEWLINE = auto()     # \n (for statement separation)


# Keyword mapping
KEYWORDS = {
    'fn': TokenType.FN,
    'let': TokenType.LET,
    'if': TokenType.IF,
    'else': TokenType.ELSE,
    'while': TokenType.WHILE,
    'return': TokenType.RETURN,
    'print': TokenType.PRINT,
}


@dataclass
class Token:
    """Represents a single token with type, value, and position information."""
    type: TokenType
    value: str
    line: int
    column: int
    
    def __repr__(self) -> str:
        if self.type == TokenType.EOF:
            return f"Token(EOF, line={self.line}, col={self.column})"
        return f"Token({self.type.name}, '{self.value}', line={self.line}, col={self.column})"


class LexerError(Exception):
    """Exception raised for lexical errors with position information."""
    
    def __init__(self, message: str, line: int, column: int):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Lexer error at line {line}, column {column}: {message}")


class Lexer:
    """
    Lexical analyzer for the custom language.
    
    Converts source code into a stream of tokens.
    Handles keywords, identifiers, numbers, operators, and punctuation.
    """
    
    def __init__(self, source: str):
        """
        Initialize the lexer with source code.
        
        Args:
            source: The source code string to tokenize
        """
        self.source = source
        self.length = len(source)
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
    
    def tokenize(self) -> List[Token]:
        """
        Tokenize the entire source code.
        
        Returns:
            List of tokens including an EOF token at the end.
            
        Raises:
            LexerError: If an invalid character or malformed token is encountered.
        """
        self.tokens = []
        
        while self.position < self.length:
            self._scan_token()
        
        # Add EOF token
        self.tokens.append(Token(TokenType.EOF, '', self.line, self.column))
        return self.tokens
    
    def _scan_token(self) -> None:
        """Scan a single token from the current position."""
        char = self._peek()
        
        # Skip whitespace (but not newlines - they're significant for statement separation)
        if char in ' \t\r':
            self._advance()
            return
        
        # Handle newlines
        if char == '\n':
            self._add_token(TokenType.NEWLINE, '\n')
            self._advance()
            return
        
        # Handle comments (// to end of line)
        if char == '/' and self._peek_next() == '/':
            self._skip_comment()
            return
        
        # Handle numbers
        if char.isdigit():
            self._scan_number()
            return
        
        # Handle identifiers and keywords
        if char.isalpha() or char == '_':
            self._scan_identifier()
            return
        
        # Handle operators and punctuation
        self._scan_operator_or_punctuation()
    
    def _scan_number(self) -> None:
        """Scan a numeric literal (integer or float)."""
        start_line = self.line
        start_column = self.column
        start_pos = self.position
        
        # Scan integer part
        while self._peek().isdigit():
            self._advance()
        
        # Scan fractional part
        if self._peek() == '.' and self._peek_next().isdigit():
            self._advance()  # consume '.'
            while self._peek().isdigit():
                self._advance()
        
        value = self.source[start_pos:self.position]
        self._add_token(TokenType.NUMBER, value, start_line, start_column)
    
    def _scan_identifier(self) -> None:
        """Scan an identifier or keyword."""
        start_line = self.line
        start_column = self.column
        start_pos = self.position
        
        while self._peek().isalnum() or self._peek() == '_':
            self._advance()
        
        value = self.source[start_pos:self.position]
        
        # Check if it's a keyword
        token_type = KEYWORDS.get(value, TokenType.IDENTIFIER)
        self._add_token(token_type, value, start_line, start_column)
    
    def _scan_operator_or_punctuation(self) -> None:
        """Scan operators and punctuation characters."""
        char = self._peek()
        start_line = self.line
        start_column = self.column
        
        # Two-character operators
        two_char = char + self._peek_next()
        
        if two_char == '==':
            self._advance()
            self._advance()
            self._add_token(TokenType.EQ_EQ, '==', start_line, start_column)
            return
        elif two_char == '!=':
            self._advance()
            self._advance()
            self._add_token(TokenType.NOT_EQ, '!=', start_line, start_column)
            return
        elif two_char == '<=':
            self._advance()
            self._advance()
            self._add_token(TokenType.LE, '<=', start_line, start_column)
            return
        elif two_char == '>=':
            self._advance()
            self._advance()
            self._add_token(TokenType.GE, '>=', start_line, start_column)
            return
        
        # Single-character tokens
        self._advance()
        
        token_map = {
            '+': TokenType.PLUS,
            '-': TokenType.MINUS,
            '*': TokenType.STAR,
            '/': TokenType.SLASH,
            '<': TokenType.LT,
            '>': TokenType.GT,
            '=': TokenType.ASSIGN,
            '(': TokenType.LPAREN,
            ')': TokenType.RPAREN,
            '{': TokenType.LBRACE,
            '}': TokenType.RBRACE,
            ',': TokenType.COMMA,
            ';': TokenType.SEMICOLON,
        }
        
        token_type = token_map.get(char)
        if token_type:
            self._add_token(token_type, char, start_line, start_column)
        else:
            raise LexerError(f"Unexpected character: '{char}'", start_line, start_column)
    
    def _skip_comment(self) -> None:
        """Skip a single-line comment (// ...)."""
        # Consume the //
        self._advance()
        self._advance()
        
        # Consume until end of line or end of file
        while self._peek() != '\n' and self._peek() != '\0':
            self._advance()
    
    def _peek(self) -> str:
        """Return the current character without advancing."""
        if self.position >= self.length:
            return '\0'
        return self.source[self.position]
    
    def _peek_next(self) -> str:
        """Return the next character without advancing."""
        if self.position + 1 >= self.length:
            return '\0'
        return self.source[self.position + 1]
    
    def _advance(self) -> str:
        """Advance position and return the consumed character."""
        if self.position >= self.length:
            return '\0'
        
        char = self.source[self.position]
        self.position += 1
        
        if char == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        
        return char
    
    def _add_token(self, token_type: TokenType, value: str, line: int = None, column: int = None) -> None:
        """Add a token to the token list."""
        if line is None:
            line = self.line
        if column is None:
            column = self.column
        self.tokens.append(Token(token_type, value, line, column))