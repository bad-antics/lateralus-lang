class Matrix:
    def __init__(self, data):
        self.data = [list(row) for row in data]
        self.rows = len(self.data)
        self.cols = len(self.data[0]) if self.rows > 0 else 0

    def det(self):
        if self.rows != self.cols:
            raise ValueError("Determinant is only defined for square matrices.")
        
        n = self.rows
        if n == 0:
            return 1.0
        
        # Work on a copy of the matrix data for numerical stability via partial pivoting
        mat = [row[:] for row in self.data]
        det_val = 1.0
        
        for i in range(n):
            # Find pivot in column i from row i to n-1
            max_el = abs(mat[i][i])
            max_row = i
            for k in range(i + 1, n):
                if abs(mat[k][i]) > max_el:
                    max_el = abs(mat[k][i])
                    max_row = k
            
            # If the maximum element is zero, the matrix is singular
            if max_el == 0.0:
                return 0.0
            
            # Swap rows if necessary
            if max_row != i:
                mat[i], mat[max_row] = mat[max_row], mat[i]
                det_val *= -1.0
            
            det_val *= mat[i][i]
            
            # Eliminate column i below row i
            for k in range(i + 1, n):
                c = mat[k][i] / mat[i][i]
                for j in range(i, n):
                    mat[k][j] -= c * mat[i][j]
                    
        return det_val