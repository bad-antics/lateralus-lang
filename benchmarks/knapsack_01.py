def max_val(a, b):
    return a if a > b else b

def item_weight(i):
    return ((i * 7 + 5) % 20) + 5

def item_value(i):
    return ((i * 13 + 11) % 75) + 20

def knapsack_rec(n, cap):
    if n <= 0 or cap <= 0:
        return 0
    w = item_weight(n - 1)
    v = item_value(n - 1)
    if w > cap:
        return knapsack_rec(n - 1, cap)
    take = v + knapsack_rec(n - 1, cap - w)
    skip = knapsack_rec(n - 1, cap)
    return max_val(take, skip)

res = 0
for _ in range(15):
    res = knapsack_rec(22, 120)
print("Knapsack Max Value: " + str(res))
