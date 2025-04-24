import os

from PyWebViewApp import testTransparent, testApi, testMenu


def show_webview():
    import webview
    webview.settings['REMOTE_DEBUGGING_PORT'] = 9222
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
    webview.settings['OPEN_DEVTOOLS_IN_DEBUG'] = True

    window = webview.create_window('心电拖拽', f"file:///{os.getcwd().replace("\\", "/")}/webview.html")
    webview.start()
    ...


if __name__ == '__main__':
    print("\n")

    # show_webview()

    # testTransparent()
    # testApi()
    testMenu()

    ...
