"""Tiny ctypes binding: only the SDL2 calls the game needs, no PySDL2 or SDL_mixer."""
import ctypes as C, os, sys
from ctypes import c_int, c_uint8, c_uint32, c_void_p, c_double, c_char_p, byref

def _load():
    d = os.environ.get("PYSDL2_DLL_PATH", "/usr/lib"); names = []
    for base in (d, "/usr/lib", "/usr/lib/aarch64-linux-gnu", "/opt/homebrew/lib", ""):
        for n in ("libSDL2-2.0.so.0", "libSDL2.so", "libSDL2-2.0.0.dylib"): names.append(os.path.join(base, n))
    for n in names:
        try: return C.CDLL(n)
        except OSError: pass
    sys.exit("SDL2 bulunamadi")
L = _load()
class Rect(C.Structure): _fields_ = [("x", c_int), ("y", c_int), ("w", c_int), ("h", c_int)]
class Spec(C.Structure):
    _fields_ = [("freq", c_int), ("format", C.c_uint16), ("channels", c_uint8), ("silence", c_uint8), ("samples", C.c_uint16),
                ("pad", C.c_uint16), ("size", c_uint32), ("cb", c_void_p), ("user", c_void_p)]
def fn(name, res, *args): f = getattr(L, "SDL_" + name); f.restype = res; f.argtypes = args; return f
P = C.POINTER(Rect)
Init = fn("Init", c_int, c_uint32); Quit = fn("Quit", None); GetError = fn("GetError", c_char_p)
SetHint = fn("SetHint", c_int, c_char_p, c_char_p); ShowCursor = fn("ShowCursor", c_int, c_int)
CreateWindow = fn("CreateWindow", c_void_p, c_char_p, c_int, c_int, c_int, c_int, c_uint32)
GetWindowSize = fn("GetWindowSize", None, c_void_p, C.POINTER(c_int), C.POINTER(c_int))
CreateRenderer = fn("CreateRenderer", c_void_p, c_void_p, c_int, c_uint32)
CreateTexture = fn("CreateTexture", c_void_p, c_void_p, c_uint32, c_int, c_int, c_int)
UpdateTexture = fn("UpdateTexture", c_int, c_void_p, c_void_p, c_char_p, c_int)
DestroyTexture = fn("DestroyTexture", None, c_void_p); BlendMode = fn("SetTextureBlendMode", c_int, c_void_p, c_int)
AlphaMod = fn("SetTextureAlphaMod", c_int, c_void_p, c_uint8); DrawBlend = fn("SetRenderDrawBlendMode", c_int, c_void_p, c_int)
Color = fn("SetRenderDrawColor", c_int, c_void_p, c_uint8, c_uint8, c_uint8, c_uint8)
FillRect = fn("RenderFillRect", c_int, c_void_p, P); Clear = fn("RenderClear", c_int, c_void_p); Clip = fn("RenderSetClipRect", c_int, c_void_p, P)
Copy = fn("RenderCopy", c_int, c_void_p, c_void_p, P, P)
CopyEx = fn("RenderCopyEx", c_int, c_void_p, c_void_p, P, P, c_double, P, c_int)
Present = fn("RenderPresent", None, c_void_p); ReadPixels = fn("RenderReadPixels", c_int, c_void_p, P, c_uint32, c_void_p, c_int)
PollEvent = fn("PollEvent", c_int, c_void_p); Ticks = fn("GetTicks", c_uint32); Delay = fn("Delay", None, c_uint32)
OpenAudio = fn("OpenAudioDevice", c_uint32, c_char_p, c_int, C.POINTER(Spec), C.POINTER(Spec), c_int)
PauseAudio = fn("PauseAudioDevice", None, c_uint32, c_int); Queue = fn("QueueAudio", c_int, c_uint32, c_char_p, c_uint32)
Queued = fn("GetQueuedAudioSize", c_uint32, c_uint32); Mix = fn("MixAudioFormat", None, c_void_p, c_char_p, C.c_uint16, c_uint32, c_int)
RGBA32 = 376840196; S16 = 0x8010
