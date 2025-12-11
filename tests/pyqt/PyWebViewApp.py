from src.pylib import logger

log = logger.get_logger()


def testTransparent():
    import webview

    html = """
    <!doctype html>
    <html lang="en">
    	<head>
    		<meta charset="utf-8">
            <title>Test app</title>
            <style>
                .frame {
                    border-radius: 5px 5px 0 0;
                    position: fixed;
                    box-sizing: border-box;
                    width: 90%;
                    height: 90%;
                    background-color: #0055e4;
                    box-shadow: inset 1px 1px 1px 0px rgba(255,255,255,.25), inset -1px -1px 1px 0px rgba(0,0,0,.25), inset 0px 2px 4px -2px rgba(255,255,255,1);
                }
                .frame>tbody>tr>td {
                    vertical-align: top;
                }
                .header {
                    box-sizing: border-box;
                    padding: 5px;
                    height: 20px;
                    font-weight: bold;
                    color: white;
                }
                .header>img {
                    height: 16px;
                    transform: translateY(3px);
                }
                .content {
                    box-sizing: border-box;
                    background-color: #f0f0e8;
                    margin: 0 5px 5px 5px ;
                }
                .bodypanel {
                    background-color: #f0f0e8;
                    height: 100%;
                    box-shadow: 1px 1px 1px 0px rgba(255,255,255,.25), -1px -1px 1px 0px rgba(0,0,0,.25), inset 0px 0px 3px -2px rgba(0,0,0,1);
                    padding: 5px;
                }
            </style>
    	</head>
    	<body>
            <table class="frame">
                <tbody>
                    <tr>
                        <td class="header">
                            <img src="folder.png"/>
                            Danger!
                        </td>
                    </tr>
                    <tr>
                        <td class="body">
                            <div class="bodypanel">
                                <b>Alert!</b><br>
                                Lorem ipsum dolor sit amet, consectetur adipiscing elit
                            </div>
                        </td>
                    </tr>
                </tbody>
            </table>
    	</body>
    </html>
    """
    # Create a transparent webview window
    webview.create_window('Transparent window', html=html, transparent=True, frameless=True)
    webview.start()
    ...


def testApi():
    import random
    import sys
    import threading
    import time

    import webview

    html = """
    <!DOCTYPE html>
    <html>
    <head lang="en">
    <meta charset="UTF-8">

    <style>
        #response-container {
            display: none;
            padding: 1rem;
            margin: 3rem 5%;
            font-size: 120%;
            border: 5px dashed #ccc;
            word-wrap: break-word;
        }

        label {
            margin-left: 0.3rem;
            margin-right: 0.3rem;
        }

        button {
            font-size: 100%;
            padding: 0.5rem;
            margin: 0.3rem;
            text-transform: uppercase;
        }

    </style>
    </head>
    <body>

    <h1>JS API Example</h1>
    <p id='pywebview-status'><i>pywebview</i> is not ready</p>

    <button onClick="initialize()">Hello Python</button><br/>
    <button id="heavy-stuff-btn" onClick="doHeavyStuff()">Perform a heavy operation</button><br/>
    <button onClick="getRandomNumber()">Get a random number</button><br/>
    <label for="name_input">Say hello to:</label><input id="name_input" placeholder="put a name here">
    <button onClick="greet()">Greet</button><br/>
    <button onClick="catchException()">Catch Exception</button><br/>

    <div id="response-container"></div>
    <script>
        window.addEventListener('pywebviewready', function() {
            var container = document.getElementById('pywebview-status')
            container.innerHTML = '<i>pywebview</i> is ready'
        })

        function showResponse(response) {
            var container = document.getElementById('response-container')

            container.innerText = response.message
            container.style.display = 'block'
        }

        function initialize() {
            pywebview.api.init().then(showResponse)
        }

        function doHeavyStuff() {
            var btn = document.getElementById('heavy-stuff-btn')

            pywebview.api.heavy_stuff.doHeavyStuff().then(function(response) {
                showResponse(response)
                btn.onclick = doHeavyStuff
                btn.innerText = 'Perform a heavy operation'
            })

            showResponse({message: 'Working...'})
            btn.innerText = 'Cancel the heavy operation'
            btn.onclick = cancelHeavyStuff
        }

        function cancelHeavyStuff() {
            pywebview.api.heavy_stuff.cancelHeavyStuff()
        }

        function getRandomNumber() {
            pywebview.api.getRandomNumber().then(showResponse)
        }

        function greet() {
            var name_input = document.getElementById('name_input').value;
            pywebview.api.sayHelloTo(name_input).then(showResponse)
        }

        function catchException() {
            pywebview.api.error().catch(showResponse)
        }

    </script>
    </body>
    </html>
    """

    class HeavyStuffAPI:
        def __init__(self):
            self.cancel_heavy_stuff_flag = False

        def doHeavyStuff(self):
            time.sleep(0.1)  # sleep to prevent from the ui thread from freezing for a moment
            now = time.time()
            self.cancel_heavy_stuff_flag = False
            for i in range(0, 1000000):
                _ = i * random.randint(0, 1000)
                if self.cancel_heavy_stuff_flag:
                    response = {'message': 'Operation cancelled'}
                    break
            else:
                then = time.time()
                response = {
                    'message': 'Operation took {0:.1f} seconds on the thread {1}'.format(
                        (then - now), threading.current_thread()
                    )
                }
            return response

        def cancelHeavyStuff(self):
            time.sleep(0.1)
            self.cancel_heavy_stuff_flag = True

    class NotExposedApi:
        def notExposedMethod(self):
            return 'This method is not exposed'

    class Api:
        heavy_stuff = HeavyStuffAPI()
        _this_wont_be_exposed = NotExposedApi()

        def init(self):
            response = {'message': 'Hello from Python {0}'.format(sys.version)}
            return response

        def getRandomNumber(self):
            response = {
                'message': 'Here is a random number courtesy of randint: {0}'.format(
                    random.randint(0, 100000000)
                )
            }
            log.info("getRandomNumber response: {}".format(response))
            return response

        def sayHelloTo(self, name):
            response = {'message': 'Hello {0}!'.format(name)}
            log.info("sayHelloTo response: {}".format(response))
            return response

        def error(self):
            raise Exception('This is a Python exception')

    api = Api()
    window = webview.create_window('JS API example', html=html, js_api=api)
    webview.start()
    ...


def testMenu():
    import webview
    import webview.menu as wm

    def change_active_window_content():
        active_window = webview.active_window()
        if active_window:
            active_window.load_html('<h1>You changed this window!</h1>')

    def click_me():
        active_window = webview.active_window()
        if active_window:
            active_window.load_html('<h1>You clicked me!</h1>')

    def do_nothing():
        pass

    def say_this_is_window_2():
        active_window = webview.active_window()
        if active_window:
            active_window.load_html('<h1>This is window 2</h2>')

    def open_file_dialog():
        active_window = webview.active_window()
        active_window.create_file_dialog(webview.SAVE_DIALOG, directory='/', save_filename='test.file')

    window_1 = webview.create_window(
        'Application Menu Example', 'https://pywebview.flowrl.com/hello'
    )
    window_2 = webview.create_window(
        'Another Window', html='<h1>Another window to test application menu</h1>'
    )

    menu_items = [
        wm.Menu(
            'Test Menu',
            [
                wm.MenuAction('Change Active Window Content', change_active_window_content),
                wm.MenuSeparator(),
                wm.Menu(
                    'Random',
                    [
                        wm.MenuAction('Click Me', click_me),
                        wm.MenuAction('File Dialog', open_file_dialog),
                    ],
                ),
            ],
        ),
        wm.Menu('Nothing Here', [wm.MenuAction('This will do nothing', do_nothing)]),
    ]

    webview.start(menu=menu_items)
    ...
