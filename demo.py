numbers = [4, 2, 9, 1, 7, 5, 3, 8, 6]


for i in range(len(numbers)):
    min_index = i
    for j in range(i + 1, len(numbers)):
        if numbers[j] < numbers[min_index]:
            min_index = j
    temp = numbers[i]
    numbers[i] = numbers[min_index]
    numbers[min_index] = temp


n = len(numbers)
for i in range(n // 2):
    temp = numbers[i]
    numbers[i] = numbers[n - i - 1]
    numbers[n - i - 1] = temp

print(numbers)

# for i in range(len(numbers)):
#     min_index = i
