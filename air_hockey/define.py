import os

WINDOW_WIDTH = 1000  # Tăng chiều rộng để phù hợp tỉ lệ 2:1
WINDOW_HEIGHT = 500  # Giữ chiều cao

COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_RED = (255, 0, 0)
COLOR_YELLOW = (255, 255, 0)
COLOR_GREEN = (0, 255, 0)
COLOR_BLUE = (0, 0, 255)

PATH_DICRECTORY = os.path.dirname(os.path.abspath(__file__))
PATH_IMAGES = os.path.join(PATH_DICRECTORY, "images/")