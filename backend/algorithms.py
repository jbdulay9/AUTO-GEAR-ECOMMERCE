def merge_sort(items, key):
    if len(items) <= 1:
        return items

    middle = len(items) // 2
    left = merge_sort(items[:middle], key)
    right = merge_sort(items[middle:], key)

    result = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])
    return result


def binary_search_prefix(sorted_items, search_text):
    # The list must already be sorted alphabetically by product name.
    search_text = search_text.lower()

    low = 0
    high = len(sorted_items) - 1
    first_match = -1

    # Find the first product whose name starts with the search text.
    while low <= high:
        middle = (low + high) // 2
        name = sorted_items[middle]["product_name"].lower()

        if name.startswith(search_text):
            first_match = middle
            high = middle - 1
        elif name < search_text:
            low = middle + 1
        else:
            high = middle - 1

    if first_match == -1:
        return []

    matches = []
    index = first_match

    while index < len(sorted_items):
        name = sorted_items[index]["product_name"].lower()
        if name.startswith(search_text):
            matches.append(sorted_items[index])
            index += 1
        else:
            break

    return matches
