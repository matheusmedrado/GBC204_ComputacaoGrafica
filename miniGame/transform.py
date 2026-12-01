import math

# O ponto é a linha [x y 1], antes da matriz, como no Mini Paint.


def translation(dx, dy):
    return [[1, 0, 0],
            [0, 1, 0],
            [dx, dy, 1]]


def rotation(angle):
    c, s = math.cos(angle), math.sin(angle)
    return [[c, s, 0],
            [-s, c, 0],
            [0, 0, 1]]


def scale(sx, sy):
    return [[sx, 0, 0],
            [0, sy, 0],
            [0, 0, 1]]


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def compose(*matrices):
    # Com o ponto em linha, a ordem do produto é a ordem das transformações.
    result = scale(1, 1)
    for matrix in matrices:
        result = multiply(result, matrix)
    return result


def apply(matrix, points):
    return [(x * matrix[0][0] + y * matrix[1][0] + matrix[2][0],
             x * matrix[0][1] + y * matrix[1][1] + matrix[2][1]) for x, y in points]
