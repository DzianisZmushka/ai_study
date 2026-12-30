"""Mini-autograd: numbers that remember how they were made. AI wrote it, and one neuron on one example works.
On a real net the gradients are wrong. Compare with a measured derivative (R1.3), find the mistakes, fix backward and the rules.

Value(data): .data is a number, .grad is 0.0 until backward. Operations: a + b, a * b, a ** n (n is a plain number),
a.relu(), a.tanh(), and everything built from them: -a, a - b, a / b. A plain number may stand on either side of + - * /.

out.backward() sets out.grad to 1 and adds to the .grad of every Value that took part in the calculation d out / d value:
  - a value used several times gets the sum over all the ways it was used (a + a and a * a too);
  - backward() is called once for one graph, but a leaf (a weight) may take part in two graphs, for example in the losses
    of two examples. Its gradients add up. backward() does not clear old gradients, as in PyTorch;
  - a long chain works: a sum of 5000 terms.
relu at zero has the derivative 0.
"""
import math


class Value:
    def __init__(self, data, parents=()):
        self.data = float(data)
        self.grad = 0.0
        self.parents = parents
        self.push = lambda: None  # sends self.grad to the parents

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other))

        def push():
            self.grad = out.grad
            other.grad = out.grad

        out.push = push
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other))

        def push():
            self.grad = other.data * out.grad
            other.grad = self.data * out.grad

        out.push = push
        return out

    def __pow__(self, n):
        out = Value(self.data**n, (self,))

        def push():
            self.grad = n * self.data ** (n - 1) * out.grad

        out.push = push
        return out

    def relu(self):
        out = Value(max(0.0, self.data), (self,))

        def push():
            self.grad = (self.data > 0) * out.grad

        out.push = push
        return out

    def tanh(self):
        out = Value(math.tanh(self.data), (self,))

        def push():
            self.grad = (1 - self.data**2) * out.grad

        out.push = push
        return out

    def backward(self):
        self.grad = 1.0
        queue, seen = [self], {self}
        while queue:
            value = queue.pop(0)
            value.push()
            for parent in value.parents:
                if parent not in seen:
                    seen.add(parent)
                    queue.append(parent)

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + -other

    def __truediv__(self, other):
        return self * (other if isinstance(other, Value) else Value(other)) ** -1

    def __rsub__(self, other):
        return -self + other

    def __rtruediv__(self, other):
        return self**-1 * other

    __radd__ = __add__
    __rmul__ = __mul__

    def __repr__(self):
        return f"Value({self.data:.4f}, grad={self.grad:.4f})"
