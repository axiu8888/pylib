from clib import EcgRespFilter


def test():
    EcgRespFilter.process_che("./CHE/侯俊成01000498-2020_08_17-08_17_53.CHE", write_txt=True, print_log=True)
    pass


if __name__ == "__main__":
    print("\n")

    test()

    pass
