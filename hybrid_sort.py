"""混合排序算法库。

对大子数组使用快速排序（三数取中 + Hoare 分区），
对小于阈值的子数组切换为插入排序，原地排序并返回列表。
"""


def hybrid_sort(arr, threshold=16):
    """对列表进行原地升序排序并返回该列表。

    Args:
        arr: 待排序的列表（原地修改）。
        threshold: 切换到插入排序的子数组长度阈值，默认 16。

    Returns:
        排序后的同一个列表对象。
    """
    if threshold < 1:
        raise ValueError("threshold must be >= 1")
    _quick_sort(arr, 0, len(arr) - 1, threshold)
    return arr


def _insertion_sort(arr, low, high):
    """对 arr[low..high] 区间执行插入排序（闭区间）。"""
    for i in range(low + 1, high + 1):
        key = arr[i]
        j = i - 1
        while j >= low and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key


def _median_of_three(arr, low, high):
    """将首、中、尾三元素就地排序，返回中位数作为枢轴值。"""
    mid = (low + high) // 2
    if arr[mid] < arr[low]:
        arr[low], arr[mid] = arr[mid], arr[low]
    if arr[high] < arr[low]:
        arr[low], arr[high] = arr[high], arr[low]
    if arr[high] < arr[mid]:
        arr[mid], arr[high] = arr[high], arr[mid]
    return arr[mid]


def _partition(arr, low, high, pivot):
    """Hoare 分区：返回下标 j，使 arr[low..j] <= pivot <= arr[j+1..high]。"""
    i = low - 1
    j = high + 1
    while True:
        i += 1
        while arr[i] < pivot:
            i += 1
        j -= 1
        while arr[j] > pivot:
            j -= 1
        if i >= j:
            return j
        arr[i], arr[j] = arr[j], arr[i]


def _quick_sort(arr, low, high, threshold):
    """对 arr[low..high] 执行混合排序：小子数组用插入排序，否则快速排序分区。"""
    while low < high:
        if high - low + 1 < threshold:
            _insertion_sort(arr, low, high)
            return

        pivot = _median_of_three(arr, low, high)
        j = _partition(arr, low, high, pivot)

        # 递归处理较小分区，循环处理较大分区，以限制递归深度。
        if (j - low + 1) < (high - j):
            _quick_sort(arr, low, j, threshold)
            low = j + 1
        else:
            _quick_sort(arr, j + 1, high, threshold)
            high = j
