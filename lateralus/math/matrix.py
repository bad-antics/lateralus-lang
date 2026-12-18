class Matrix:
    def __init__(self, data):
        self.data = data

    def determinant(self):
        # Assuming square matrix
        n = len(self.data)
        if n == 1:
            return self.data[0][0]
        if n == 2:
            return self.data[0][0] * self.data[1][1] - self.data[0][1] * self.data[1][0]
        # General determinant calculation can go here
        raise NotImplementedError("Determinant for n > 2 not implemented in this snippet")

    def inverse(self):
        n = len(self.data)
        if n == 2:
            det = self.determinant()
            if det == 0:
                raise ValueError("Matrix is singular and cannot be inverted.")
            a, b = self.data[0][0], self.data[0][1]
            c, d = self.data[1][0], self.data[1][1]
            inv_det = 1.0 / det
            return Matrix([
                [d * inv_det, -b * inv_det],
                [-c * inv_det, a * inv_det]
            ])
        raise NotImplementedError("Inverse for n != 2 not implemented in this snippet")