import numpy as np


def sigmoid(x):
    """Sigmoid activation function."""
    return 1 / (1 + np.exp(-x))


def sigmoid_derivative(x):
    """Derivative of sigmoid function."""
    return x * (1 - x)


class NeuralNetwork:
    """A simple 2-layer neural network with sigmoid activation."""

    def __init__(self, input_size, hidden_size, output_size, learning_rate=0.1):
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.output_size = output_size
        self.learning_rate = learning_rate

        # Initialize weights with random values
        np.random.seed(42)
        self.weights_input_hidden = np.random.randn(input_size, hidden_size)
        self.weights_hidden_output = np.random.randn(hidden_size, output_size)

        # Initialize biases
        self.bias_hidden = np.zeros((1, hidden_size))
        self.bias_output = np.zeros((1, output_size))

    def forward(self, X):
        """Forward propagation."""
        self.hidden_input = np.dot(X, self.weights_input_hidden) + self.bias_hidden
        self.hidden_output = sigmoid(self.hidden_input)

        self.output_input = np.dot(self.hidden_output, self.weights_hidden_output) + self.bias_output
        self.predicted_output = sigmoid(self.output_input)

        return self.predicted_output

    def backward(self, X, y, output):
        """Backward propagation."""
        # Output layer error
        output_error = y - output
        output_delta = output_error * sigmoid_derivative(output)

        # Hidden layer error
        hidden_error = output_delta.dot(self.weights_hidden_output.T)
        hidden_delta = hidden_error * sigmoid_derivative(self.hidden_output)

        # Update weights and biases
        self.weights_hidden_output += self.hidden_output.T.dot(output_delta) * self.learning_rate
        self.bias_output += np.sum(output_delta, axis=0, keepdims=True) * self.learning_rate

        self.weights_input_hidden += X.T.dot(hidden_delta) * self.learning_rate
        self.bias_hidden += np.sum(hidden_delta, axis=0, keepdims=True) * self.learning_rate

    def train(self, X, y, epochs):
        """Train the neural network."""
        for epoch in range(epochs):
            output = self.forward(X)
            self.backward(X, y, output)

            if epoch % 1000 == 0:
                loss = np.mean(np.square(y - output))
                print(f"Epoch {epoch}: Loss = {loss:.6f}")

    def predict(self, X):
        """Make predictions."""
        return self.forward(X)


def main():
    # XOR training data
    X = np.array([
        [0, 0],
        [0, 1],
        [1, 0],
        [1, 1]
    ])

    y = np.array([
        [0],
        [1],
        [1],
        [0]
    ])

    # Create and train the network
    nn = NeuralNetwork(input_size=2, hidden_size=4, output_size=1, learning_rate=0.5)

    print("Training on XOR problem...")
    print("=" * 40)
    nn.train(X, y, epochs=10000)
    print("=" * 40)

    # Final predictions
    print("\nFinal Predictions:")
    print("-" * 40)
    predictions = nn.predict(X)

    for i in range(len(X)):
        predicted = predictions[i][0]
        actual = y[i][0]
        rounded = round(predicted)
        status = "✓" if rounded == actual else "✗"
        print(f"Input: {X[i]} -> Predicted: {predicted:.4f} (rounded: {rounded}) | Actual: {actual} {status}")

    print("-" * 40)
    accuracy = np.mean([round(p[0]) == y[i][0] for i, p in enumerate(predictions)]) * 100
    print(f"Accuracy: {accuracy:.1f}%")


if __name__ == "__main__":
    main()
