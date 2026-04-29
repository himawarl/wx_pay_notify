from _bootstrap import add_src_to_path

add_src_to_path()

from wx_pay_notify.api.app import main  # noqa: E402


if __name__ == "__main__":
    main()
