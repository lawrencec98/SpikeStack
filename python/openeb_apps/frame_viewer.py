from metavision_sdk_stream import Camera, CameraStreamSlicer
from metavision_sdk_core import BaseFrameGenerationAlgorithm
from metavision_sdk_ui import MTWindow, BaseWindow, EventLoop, UIAction, UIKeyEvent

import numpy as np


def main():

    equivalent_fps = 30
    accumulation_time = 35 #ms

    camera = Camera.from_file("/home/lawrence/Downloads/hand_spinner.hdf5")

    slicer = CameraStreamSlicer(camera.move())
    width = slicer.camera().width()
    height = slicer.camera().height()

    frame = np.zeros((height,width,3), np.uint8)

    with MTWindow(title="FrameViewer Window", width=width, height=height, mode=BaseWindow.RenderMode.BGR) as window: # Could try changing zeros to 1 channel and RenderMode=GRAY
        def keyboard_cb(key, scancode, action, mods):
            if key == UIKeyEvent.KEY_ESCAPE or key == UIKeyEvent.KEY_Q:
                window.set_close_flag()

        window.set_keyboard_callback(keyboard_cb)


        for slice in slicer:
            
            EventLoop.poll_and_dispatch()
            BaseFrameGenerationAlgorithm.generate_frame(slice.events, frame)
            window.show_async(frame)

            if window.should_close():
                break



if __name__ == "__main__":
    main()