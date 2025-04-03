from pylib.core import utils
from pylib.logger import get_logger


log = get_logger()


# 启动 Flask 应用
if __name__ == '__main__':
    # print("\n")

    log.info(f"{'[ DEBUG ] ' if utils.debug else ''}server start ...")

    # if utils.debug:
    #     app.run(port=80)
    # else:
    #     import pywsgi
    #     server = pywsgi.WSGIServer(('0.0.0.0', 80), app)
    #     server.serve_forever()
    #     app.run()

    ...
