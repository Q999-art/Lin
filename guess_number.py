"""猜数字游戏：随机生成 1-100 的整数，循环猜测直到 Bingo。"""

import random


def main() -> None:
    target = random.randint(1, 100)
    print("我想了一个 1 到 100 之间的整数，来猜猜看吧！")

    while True:
        try:
            raw = input("请输入你的猜测: ")
        except EOFError:
            # 管道/重定向场景下输入流结束，安全退出
            break

        # 处理纯空白输入
        stripped = raw.strip()
        if stripped == "":
            print("无效")
            continue

        try:
            guess = int(stripped)
        except ValueError:
            print("无效")
            continue

        if guess > target:
            print("Too big")
        elif guess < target:
            print("Too small")
        else:
            print("Bingo")
            break


if __name__ == "__main__":
    main()
