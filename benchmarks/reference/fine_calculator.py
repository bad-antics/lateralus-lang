def calculate_fine(checkout_day, due_day, return_day, grace_days, daily_fine, fine_cap):
    if return_day <= due_day + grace_days:
        return 0
    late_days = return_day - (due_day + grace_days)
    fine = late_days * daily_fine
    return min(fine, fine_cap)

# Example usage
checkout_day = 1
_due_day = 10
due_day = _due_day - 1
return_day = 15
grace_days = 2
daily_fine = 1
cap = 5

books = [
    {'checkout_day': checkout_day, 'due_day': due_day, 'return_day': return_day, 'grace_days': grace_days, 'daily_fine': daily_fine, 'cap': cap},
    {'checkout_day': checkout_day, 'due_day': due_day, 'return_day': due_day + grace_days, 'grace_days': grace_days, 'daily_fine': daily_fine, 'cap': cap},
    {'checkout_day': checkout_day, 'due_day': due_day, 'return_day': due_day + grace_days + 1, 'grace_days': grace_days, 'daily_fine': daily_fine, 'cap': cap},
    {'checkout_day': checkout_day, 'due_day': due_day, 'return_day': due_day + grace_days + 2, 'grace_days': grace_days, 'daily_fine': daily_fine, 'cap': cap},
]

total_fine = 0
for book in books:
    fine = calculate_fine(**book)
    print(f'Book fine: {fine}')
    total_fine += fine

print(f'Total fine: {total_fine}')
