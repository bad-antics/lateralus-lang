"""
Otsu's threshold selection method for a 256-bin grayscale histogram.
Python reference implementation.
"""

def otsu_threshold(hist):
    """
    Given a list of 256 integer frequency bins (grayscale histogram),
    returns the optimal threshold (0 to 255) that maximizes between-class variance.
    If histogram is empty or all zeros, returns 0.
    When scores tie, returns the lowest optimal threshold.
    """
    total = sum(hist)
    if total == 0:
        return 0

    sum_total = sum(i * count for i, count in enumerate(hist))
    sum_background = 0
    w_background = 0
    max_variance = -1.0
    best_threshold = 0

    for t in range(len(hist)):
        w_background += hist[t]
        if w_background == 0:
            continue
        
        w_foreground = total - w_background
        if w_foreground == 0:
            break

        sum_background += t * hist[t]
        m_background = sum_background / w_background
        m_foreground = (sum_total - sum_background) / w_foreground

        var_between = w_background * w_foreground * (m_background - m_foreground) ** 2

        if var_between > max_variance:
            max_variance = var_between
            best_threshold = t

    return best_threshold