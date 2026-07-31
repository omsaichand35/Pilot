"""
Parser for the BytecodeVM custom language.

Recursive descent parser with precedence climbing for expressions.
Produces an Abstract Syntax Tree (AST) from a stream of tokens.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Union, Any
from enum import Enum, auto

from bytecodevm.compiler.lexer import Token, TokenType, LexerError


class ParseError(Exception):
    """Exception raised for parsing errors with position information."""
    
    def __init__(self, message: str, token: Token):
        self.message = message
        self.token = token
        super().__init__(f"Parse error at line {token.line}, column {token.column}: {message}")


# =============================================================================
# AST Node Definitions
# =============================================================================

class NodeType(Enum):
    """Types of AST nodes."""
    PROGRAM = auto()
    FUNCTION = auto()
    
    # Statements
    LET = auto()
    IF = auto()
    WHILE = auto()
    RETURN = auto()
    PRINT = auto()
    EXPRESSION_STMT = auto()
    BLOCK = auto()
    
    # Expressions
    BINARY = auto()
    UNARY = auto()
    CALL = auto()
    VARIABLE = auto()
    NUMBER = auto()
    ASSIGN = auto()


@dataclass
class ASTNode:
    """Base class for all AST nodes."""
    node_type: NodeType
    line: int
    column: int
    
    def __repr__(self) -> str:
        return self._repr_helper()
    
    def _repr_helper(self, indent: int = 0) -> str:
        """Helper for pretty-printing AST."""
        prefix = "  " * indent
        attrs = []
        for key, value in self.__dict__.items():
            if key not in ('node_type', 'line', 'column'):
                if isinstance(value, list):
                    if value:
                        items = ",\n".join(
                            "  " * (indent + 1) + (item._repr_helper(indent + 1) if isinstance(item, ASTNode) else repr(item))
                            for item in value
                        )
                        attrs.append(f"{key}=[\n{items}\n{prefix}  ]")
                    else:
                        attrs.append(f"{key}=[]")
                elif isinstance(value, ASTNode):
                    attrs.append(f"{key}=\n{value._repr_helper(indent + 1)}")
                else:
                    attrs.append(f"{key}={repr(value)}")
        attr_str = ", ".join(attrs)
        return f"{prefix}{self.node_type.name}({attr_str})"


@dataclass
class Program(ASTNode):
    """Root node containing a list of function declarations."""
    functions: List['FunctionDecl']
    
    def __init__(self, functions: List['FunctionDecl'], line: int = 1, column: int = 1):
        super().__init__(NodeType.PROGRAM, line, column)
        self.functions = functions


@dataclass
class FunctionDecl(ASTNode):
    """Function declaration: fn name(params) { body }"""
    name: str
    params: List[str]
    body: 'Block'
    
    def __init__(self, name: str, params: List[str], body: 'Block', line: int, column: int):
        super().__init__(NodeType.FUNCTION, line, column)
        self.name = name
        self.params = params
        self.body = body


@dataclass
class Block(ASTNode):
    """Block statement: { statements }"""
    statements: List['Statement']
    
    def __init__(self, statements: List['Statement'], line: int, column: int):
        super().__init__(NodeType.BLOCK, line, column)
        self.statements = statements


# Statement base type
Statement = Union[
    'LetStmt', 'IfStmt', 'WhileStmt', 'ReturnStmt', 
    'PrintStmt', 'ExpressionStmt', 'Block'
]


@dataclass
class LetStmt(ASTNode):
    """Variable declaration: let name = expr;"""
    name: str
    initializer: Optional['Expression']
    
    def __init__(self, name: str, initializer: Optional['Expression'], line: int, column: int):
        super().__init__(NodeType.LET, line, column)
        self.name = name
        self.initializer = initializer


@dataclass
class IfStmt(ASTNode):
    """If statement: if (condition) then_branch else else_branch"""
    condition: 'Expression'
    then_branch: 'Statement'
    else_branch: Optional['Statement']
    
    def __init__(self, condition: 'Expression', then_branch: 'Statement', 
                 else_branch: Optional['Statement'], line: int, column: int):
        super().__init__(NodeType.IF, line, column)
        self.condition = condition
        self.then_branch = then_branch
        self.else_branch = else_branch


@dataclass
class WhileStmt(ASTNode):
    """While loop: while (condition) body"""
    condition: 'Expression'
    body: 'Statement'
    
    def __init__(self, condition: 'Expression', body: 'Statement', line: int, column: int):
        super().__init__(NodeType.WHILE, line, column)
        self.condition = condition
        self.body = body


@dataclass
class ReturnStmt(ASTNode):
    """Return statement: return expr;"""
    value: Optional['Expression']
    
    def __init__(self, value: Optional['Expression'], line: int, column: int):
        super().__init__(NodeType.RETURN, line, column)
        self.value = value


@dataclass
class PrintStmt(ASTNode):
    """Print statement: print expr;"""
    value: 'Expression'
    
    def __init__(self, value: 'Expression', line: int, column: int):
        super().__init__(NodeType.PRINT, line, column)
        self.value = value


@dataclass
class ExpressionStmt(ASTNode):
    """Expression statement: expr;"""
    expression: 'Expression'
    
    def __init__(self, expression: 'Expression', line: int, column: int):
        super().__init__(NodeType.EXPRESSION_STMT, line, column)
        self.expression = expression


# Expression base type
Expression = Union[
    'BinaryExpr', 'UnaryExpr', 'CallExpr', 
    'VariableExpr', 'NumberExpr', 'AssignExpr'
]


@dataclass
class BinaryExpr(ASTNode):
    """Binary operation: left op right"""
    left: 'Expression'
    operator: TokenType
    right: 'Expression'
    
    def __init__(self, left: 'Expression', operator: TokenType, right: 'Expression', line: int, column: int):
        super().__init__(NodeType.BINARY, line, column)
        self.left = left
        self.operator = operator
        self.right = right


@dataclass
class UnaryExpr(ASTNode):
    """Unary operation: op operand"""
    operator: TokenType
    operand: 'Expression'
    
    def __init__(self, operator: TokenType, operand: 'Expression', line: int, column: int):
        super().__init__(NodeType.UNARY, line, column)
        self.operator = operator
        self.operand = operand


@dataclass
class CallExpr(ASTNode):
    """Function call: name(args)"""
    callee: 'Expression'
    arguments: List['Expression']
    
    def __init__(self, callee: 'Expression', arguments: List['Expression'], line: int, column: int):
        super().__init__(NodeType.CALL, line, column)
        self.callee = callee
        self.arguments = arguments


@dataclass
class VariableExpr(ASTNode):
    """Variable reference: name"""
    name: str
    
    def __init__(self, name: str, line: int, column: int):
        super().__init__(NodeType.VARIABLE, line, column)
        self.name = name


@dataclass
class NumberExpr(ASTNode):
    """Numeric literal: 123 or 3.14"""
    value: float
    
    def __init__(self, value: float, line: int, column: int):
        super().__init__(NodeType.NUMBER, line, column)
        self.value = value


@dataclass
class AssignExpr(ASTNode):
    """Assignment: name = value"""
    name: str
    value: 'Expression'
    
    def __init__(self, name: str, value: 'Expression', line: int, column: int):
        super().__init__(NodeType.ASSIGN, line, column)
        self.name = name
        self.value = value


# =============================================================================
# Parser Implementation
# =============================================================================

class Parser:
    """
    Recursive descent parser with precedence climbing for expressions.
    
    Grammar:
        program        → function*
        function       → "fn" IDENTIFIER "(" parameters? ")" block
        parameters     → IDENTIFIER ("," IDENTIFIER)*
        block          → "{" declaration* "}"
        declaration    → let_stmt | statement
        let_stmt       → "let" IDENTIFIER ("=" expression)? ";"
        statement      → expr_stmt | if_stmt | while_stmt | return_stmt | print_stmt | block
        expr_stmt      → expression ";"
        if_stmt        → "if" "(" expression ")" statement ("else" statement)?
        while_stmt     → "while" "(" expression ")" statement
        return_stmt    → "return" expression? ";"
        print_stmt     → "print" expression ";"
        expression     → assignment
        assignment     → IDENTIFIER "=" assignment | logic_or
        logic_or       → logic_and ("||" logic_and)*
        logic_and      → equality ("&&" equality)*
        equality       → comparison (("==" | "!=") comparison)*
        comparison     → term ((">" | ">=" | "<" | "<=") term)*
        term           → factor (("+" | "-") factor)*
        factor         → unary (("*" | "/") unary)*
        unary          → ("!" | "-") unary | call
        call           → primary "(" arguments? ")"
        arguments      → expression ("," expression)*
        primary        → NUMBER | IDENTIFIER | "(" expression ")"
    """
    
    # Operator precedence levels (higher number = higher precedence)
    PRECEDENCE = {
        TokenType.ASSIGN: 1,
        # Logical operators (not in current lexer but reserved)
        TokenType.PLUS: 10,
        TokenType.MINUS: 10,
        TokenType.STAR: 20,
        TokenType.SLASH: 20,
        TokenType.EQ_EQ: 15,
        TokenType.NOT_EQ: 15,
        TokenType.LT: 15,
        TokenType.GT: 15,
        TokenType.LE: 15,
        TokenType.GE: 15,
    }
    
    def __init__(self, tokens: List[Token]):
        """
        Initialize the parser with a list of tokens.
        
        Args:
            tokens: List of tokens from the lexer
        """
        self.tokens = tokens
        self.current = 0
        self.errors: List[ParseError] = []
    
    def parse(self) -> Program:
        """
        Parse the token stream into an AST.
        
        Returns:
            Program AST node
            
        Raises:
            ParseError: If parsing fails
        """
        functions = []
        
        while not self._check(TokenType.EOF):
            try:
                func = self._function_declaration()
                if func:
                    functions.append(func)
            except ParseError as e:
                self.errors.append(e)
                self._synchronize()
        
        if self.errors:
            raise self.errors[0]
        
        return Program(functions)
    
    # =========================================================================
    # Declaration Parsing
    # =========================================================================
    
    def _function_declaration(self) -> Optional[FunctionDecl]:
        """Parse function declaration: fn name(params) { body }"""
        fn_token = self._consume(TokenType.FN, "Expected 'fn' keyword")
        name_token = self._consume(TokenType.IDENTIFIER, "Expected function name")
        
        self._consume(TokenType.LPAREN, "Expected '(' after function name")
        
        params = []
        if not self._check(TokenType.RPAREN):
            params.append(self._consume(TokenType.IDENTIFIER, "Expected parameter name").value)
            while self._match(TokenType.COMMA):
                params.append(self._consume(TokenType.IDENTIFIER, "Expected parameter name").value)
        
        self._consume(TokenType.RPAREN, "Expected ')' after parameters")
        
        body = self._block()
        
        return FunctionDecl(name_token.value, params, body, fn_token.line, fn_token.column)
    
    def _block(self) -> Block:
        """Parse block: { statements }"""
        brace_token = self._consume(TokenType.LBRACE, "Expected '{'")
        statements = []
        
        while not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
            stmt = self._declaration()
            if stmt:
                statements.append(stmt)
        
        self._consume(TokenType.RBRACE, "Expected '}' after block")
        return Block(statements, brace_token.line, brace_token.column)
    
    def _declaration(self) -> Optional[Statement]:
        """Parse declaration: let_stmt | statement"""
        if self._match(TokenType.LET):
            return self._let_statement()
        return self._statement()
    
    def _let_statement(self) -> LetStmt:
        """Parse let statement: let name = expr;"""
        let_token = self._previous()
        name_token = self._consume(TokenType.IDENTIFIER, "Expected variable name")
        
        initializer = None
        if self._match(TokenType.ASSIGN):
            initializer = self._expression()
        
        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return LetStmt(name_token.value, initializer, let_token.line, let_token.column)
    
    # =========================================================================
    # Statement Parsing
    # =========================================================================
    
    def _statement(self) -> Statement:
        """Parse statement: expr_stmt | if_stmt | while_stmt | return_stmt | print_stmt | block"""
        if self._match(TokenType.IF):
            return self._if_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.PRINT):
            return self._print_statement()
        if self._check(TokenType.LBRACE):
            return self._block()
        return self._expression_statement()
    
    def _if_statement(self) -> IfStmt:
        """Parse if statement: if (condition) then_branch else else_branch"""
        if_token = self._previous()
        self._consume(TokenType.LPAREN, "Expected '(' after 'if'")
        condition = self._expression()
        self._consume(TokenType.RPAREN, "Expected ')' after if condition")
        
        then_branch = self._statement()
        else_branch = None
        if self._match(TokenType.ELSE):
            else_branch = self._statement()
        
        return IfStmt(condition, then_branch, else_branch, if_token.line, if_token.column)
    
    def _while_statement(self) -> WhileStmt:
        """Parse while statement: while (condition) body"""
        while_token = self._previous()
        self._consume(TokenType.LPAREN, "Expected '(' after 'while'")
        condition = self._expression()
        self._consume(TokenType.RPAREN, "Expected ')' after while condition")
        body = self._statement()
        return WhileStmt(condition, body, while_token.line, while_token.column)
    
    def _return_statement(self) -> ReturnStmt:
        """Parse return statement: return expr;"""
        return_token = self._previous()
        value = None
        if not self._check(TokenType.SEMICOLON):
            value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after return value")
        return ReturnStmt(value, return_token.line, return_token.column)
    
    def _print_statement(self) -> PrintStmt:
        """Parse print statement: print expr;"""
        print_token = self._previous()
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after print value")
        return PrintStmt(value, print_token.line, print_token.column)
    
    def _expression_statement(self) -> ExpressionStmt:
        """Parse expression statement: expr;"""
        expr = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after expression")
        return ExpressionStmt(expr, expr.line, expr.column)
    
    # =========================================================================
    # Expression Parsing (Precedence Climbing)
    # =========================================================================
    
    def _expression(self) -> Expression:
        """Parse expression (entry point - lowest precedence)."""
        return self._assignment()
    
    def _assignment(self) -> Expression:
        """Parse assignment: IDENTIFIER '=' assignment | logic_or"""
        expr = self._logic_or()
        
        if self._match(TokenType.ASSIGN):
            equals_token = self._previous()
            if isinstance(expr, VariableExpr):
                value = self._assignment()
                return AssignExpr(expr.name, value, equals_token.line, equals_token.column)
            else:
                raise ParseError("Invalid assignment target", equals_token)
        
        return expr
    
    def _logic_or(self) -> Expression:
        """Parse logical OR (not in current lexer, placeholder for future)."""
        return self._logic_and()
    
    def _logic_and(self) -> Expression:
        """Parse logical AND (not in current lexer, placeholder for future)."""
        return self._equality()
    
    def _equality(self) -> Expression:
        """Parse equality: comparison (('==' | '!=') comparison)*"""
        expr = self._comparison()
        
        while self._match(TokenType.EQ_EQ, TokenType.NOT_EQ):
            operator = self._previous().type
            right = self._comparison()
            expr = BinaryExpr(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def _comparison(self) -> Expression:
        """Parse comparison: term (('>' | '>=' | '<' | '<=') term)*"""
        expr = self._term()
        
        while self._match(TokenType.GT, TokenType.GE, TokenType.LT, TokenType.LE):
            operator = self._previous().type
            right = self._term()
            expr = BinaryExpr(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def _term(self) -> Expression:
        """Parse term: factor (('+' | '-') factor)*"""
        expr = self._factor()
        
        while self._match(TokenType.PLUS, TokenType.MINUS):
            operator = self._previous().type
            right = self._factor()
            expr = BinaryExpr(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def _factor(self) -> Expression:
        """Parse factor: unary (('*' | '/') unary)*"""
        expr = self._unary()
        
        while self._match(TokenType.STAR, TokenType.SLASH):
            operator = self._previous().type
            right = self._unary()
            expr = BinaryExpr(expr, operator, right, expr.line, expr.column)
        
        return expr
    
    def _unary(self) -> Expression:
        """Parse unary: ('!' | '-') unary | call"""
        if self._match(TokenType.MINUS):
            operator = self._previous().type
            operand = self._unary()
            return UnaryExpr(operator, operand, operator.line, operator.column)
        
        return self._call()
    
    def _call(self) -> Expression:
        """Parse call: primary '(' arguments? ')'"""
        expr = self._primary()
        
        while True:
            if self._match(TokenType.LPAREN):
                expr = self._finish_call(expr)
            else:
                break
        
        return expr
    
    def _finish_call(self, callee: Expression) -> CallExpr:
        """Parse argument list for function call."""
        paren_token = self._previous()
        arguments = []
        
        if not self._check(TokenType.RPAREN):
            arguments.append(self._expression())
            while self._match(TokenType.COMMA):
                arguments.append(self._expression())
        
        self._consume(TokenType.RPAREN, "Expected ')' after arguments")
        return CallExpr(callee, arguments, paren_token.line, paren_token.column)
    
    def _primary(self) -> Expression:
        """Parse primary: NUMBER | IDENTIFIER | '(' expression ')'"""
        if self._match(TokenType.NUMBER):
            token = self._previous()
            return NumberExpr(float(token.value), token.line, token.column)
        
        if self._match(TokenType.IDENTIFIER):
            token = self._previous()
            return VariableExpr(token.value, token.line, token.column)
        
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._consume(TokenType.RPAREN, "Expected ')' after expression")
            return expr
        
        raise ParseError("Expected expression", self._peek())
    
    # =========================================================================
    # Helper Methods
    # =========================================================================
    
    def _match(self, *types: TokenType) -> bool:
        """Check if current token matches any of the given types, advance if so."""
        for token_type in types:
            if self._check(token_type):
                self._advance()
                return True
        return False
    
    def _check(self, token_type: TokenType) -> bool:
        """Check if current token is of the given type."""
        if self._is_at_end():
            return False
        return self._peek().type == token_type
    
    def _advance(self) -> Token:
        """Advance to next token and return previous."""
        if not self._is_at_end():
            self.current += 1
        return self._previous()
    
    def _is_at_end(self) -> bool:
        """Check if we've reached the end of tokens."""
        return self._peek().type == TokenType.EOF
    
    def _peek(self) -> Token:
        """Return current token without consuming."""
        return self.tokens[self.current]
    
    def _previous(self) -> Token:
        """Return the most recently consumed token."""
        return self.tokens[self.current - 1]
    
    def _consume(self, token_type: TokenType, message: str) -> Token:
        """Consume token of expected type or raise ParseError."""
        if self._check(token_type):
            return self._advance()
        raise ParseError(message, self._peek())
    
    def _synchronize(self) -> None:
        """Synchronize parser after error by advancing to next statement."""
        self._advance()
        
        while not self._is_at_end():
            if self._previous().type == TokenType.SEMICOLON:
                return
            
            if self._peek().type in (TokenType.FN, TokenType.LET, TokenType.IF, 
                                      TokenType.WHILE, TokenType.RETURN, TokenType.PRINT):
                return
            
            self._advance()


def parse(source: str) -> Program:
    """
    Convenience function to parse source code directly.
    
    Args:
        source: Source code string
        
    Returns:
        Program AST node
    """
    from bytecodevm.compiler.lexer import Lexer
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()