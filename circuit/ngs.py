"""Minimal ctypes driver for libngspice: run a netlist, return vectors as numpy arrays."""
import ctypes as C, numpy as np
lib = C.CDLL('/usr/lib/x86_64-linux-gnu/libngspice.so.0')
_out = []
SendChar = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
SendStat = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
Exit = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
_cbs = (SendChar(lambda s, i, p: _out.append(s.decode(errors='ignore')) or 0),
        SendStat(lambda s, i, p: 0), Exit(lambda *a: 0))
lib.ngSpice_Init(_cbs[0], _cbs[1], _cbs[2], None, None, None, None)
class VI(C.Structure):
    _fields_ = [('v_name', C.c_char_p), ('v_type', C.c_int), ('v_flags', C.c_short),
                ('v_realdata', C.POINTER(C.c_double)), ('v_compdata', C.c_void_p), ('v_length', C.c_int)]
lib.ngGet_Vec_Info.restype = C.POINTER(VI)
def cmd(s): lib.ngSpice_Command(s.encode())
def run(netlist, vecs):
    lines = [l for l in netlist.strip().split('\n')] + ['.end']
    arr = (C.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    cmd('remcirc'); lib.ngSpice_Circ(arr); cmd('run')
    res = {}
    for v in vecs:
        p = lib.ngGet_Vec_Info(v.encode())
        if not p: raise RuntimeError(f'no vector {v}\n' + ''.join(_out[-30:]))
        res[v] = np.ctypeslib.as_array(p.contents.v_realdata, shape=(p.contents.v_length,)).copy()
    return res
