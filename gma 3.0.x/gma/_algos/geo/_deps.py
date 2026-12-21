# -*- coding: utf-8 -*-
'''_core 加载失败时的同名 DLL 冲突诊断。'''

import os
import sys


_LIB = os.path.abspath(os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), '_lib'
        ))
_LIB_LC = os.path.normcase(_LIB)
_EXPECTED_DLLS = 53
_CRITICAL = ('libcrypto-3-x64.dll', 'libssl-3-x64.dll', 'hdf5.dll', 'hdf5_hl.dll',
    'hdf5_cpp.dll')


def _loaded_modules_():
    '''返回进程内已加载模块 {小写文件名: 完整路径}，枚举失败返回 None。'''
    import ctypes
    import ctypes.wintypes as wt

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    k32.GetCurrentProcess.restype = wt.HANDLE
    psapi.EnumProcessModules.argtypes = [
        wt.HANDLE, ctypes.POINTER(wt.HMODULE), wt.DWORD, ctypes.POINTER(wt.DWORD)]
    psapi.GetModuleFileNameExW.argtypes = [wt.HANDLE, wt.HMODULE, wt.LPWSTR, wt.DWORD]

    handle = k32.GetCurrentProcess()
    modules = (wt.HMODULE * 8192)()
    needed = wt.DWORD(0)
    if not psapi.EnumProcessModules(handle, modules, ctypes.sizeof(modules),
        ctypes.byref(needed)):
        return None

    buffer = ctypes.create_unicode_buffer(2048)
    result = {}
    for i in range(needed.value // ctypes.sizeof(wt.HMODULE)):
        length = psapi.GetModuleFileNameExW(handle, modules[i], buffer, 2048)
        path = buffer.value[:length]
        result[os.path.basename(path).lower()] = path
    return result


def _file_version_(path):
    '''取 DLL 版本号，兼容打包进 major 字段的写法。'''
    try:
        import ctypes

        size = ctypes.windll.version.GetFileVersionInfoSizeW(path, None)
        if not size:
            return ''
        data = ctypes.create_string_buffer(size)
        if not ctypes.windll.version.GetFileVersionInfoW(path, 0, size, data):
            return ''

        class _Info(ctypes.Structure):
            _fields_ = [('sig', ctypes.c_uint32), ('ver', ctypes.c_uint32),
                        ('major', ctypes.c_uint32), ('minor', ctypes.c_uint32),
                        ('build', ctypes.c_uint32), ('release', ctypes.c_uint32)]

        pointer = ctypes.c_void_p()
        length = ctypes.c_uint()
        if not ctypes.windll.version.VerQueryValueW(data, '\\', ctypes.byref(pointer),
            ctypes.byref(length)):
            return ''
        info = ctypes.cast(pointer, ctypes.POINTER(_Info)).contents
        if info.major > 0xFFFF or info.build > 0xFFFF:
            return f'{info.major >> 16}.{info.major & 0xFFFF}'
        if info.minor:
            return f'{info.major}.{info.minor}'
        return f'{info.major}'
    except Exception:
        return ''


def _conflicts_():
    '''返回被外部同名 DLL 顶替的条目，按危险度排序。'''
    if not os.path.isdir(_LIB):
        return []
    try:
        private = set(
            name.lower() for name in os.listdir(_LIB) if name.lower().endswith('.dll'))
    except OSError:
        return []
    loaded = _loaded_modules_() or {}
    head = _LIB_LC + os.sep
    found = []
    for name in sorted(private):
        path = loaded.get(name)
        if not path or os.path.normcase(path).startswith(head):
            continue
        pv = _file_version_(os.path.join(_LIB, name))
        av = _file_version_(path)
        if name in _CRITICAL:
            level = 0
        elif pv and av and pv != av:
            level = 1
        else:
            level = 2
        found.append({'name': name, 'private': os.path.join(_LIB, name), 'actual': path,
                      'pv': pv, 'av': av, 'level': level})
    found.sort(key=lambda c: (c['level'], c['name']))
    return found


def _possible_sources_():
    '''按已导入模块猜测冲突来源。'''
    watched = [('h5py', 'hdf5'), ('h5netcdf', 'hdf5'),
               ('hashlib', 'libcrypto'), ('matplotlib.pyplot', 'libcrypto')]
    if 'matplotlib.pyplot' not in sys.modules and 'matplotlib.image' in sys.modules:
        watched.append(('matplotlib.image', 'libcrypto'))
    return [f'{m} (touches {r})' for m, r in watched if m in sys.modules]


def _explain_dll_error_(error):
    '''把 _core 加载失败翻译成同名 DLL 冲突说明。'''
    if os.environ.get('GMA_DLL_DIAG', '1') == '0':
        return error
    if not sys.platform.startswith('win'):
        return error

    lines = [
        'gma private GDAL dependencies failed to load: _core.pyd could not be imported.'
        ,
             f'Original error: {type(error).__name__}: {error}', '']

    conflicts = _conflicts_()
    if conflicts:
        lines.append('Same-name DLL conflict detected ' '(Windows binds an already '
            'loaded module first and does ' 'not check its version):')
        differs, others = [], []
        for c in conflicts:
            if c['level'] == 0:
                private_tag = f' ({c["pv"]})' if c['pv'] else ''
                loaded_tag = f' ({c["av"]})' if c['av'] else ''
                lines.append(f'  - {c["name"]}  [critical]')
                lines.append(f'      gma private : {c["private"]}{private_tag}')
                lines.append(f'      loaded      : {c["actual"]}{loaded_tag}')
            elif c['level'] == 1:
                differs.append(f'{c["name"]} ({c["pv"]} -> {c["av"]})')
            else:
                others.append(c['name'])
        if differs:
            lines.append('  Version differs, symbols happen to be compatible:')
            lines.append('      ' + ', '.join(differs))
        if others:
            lines.append('  Version identical or unknown:')
            lines.append('      ' + ', '.join(others))
        sources = _possible_sources_()
        if sources:
            lines.append('')
            lines.append(f'Likely source: {", ".join(sources)}')
    else:
        lines.append('No DLL in gma._lib was overridden by an external module.')
        try:
            count = len([n for n in os.listdir(_LIB) if n.lower().endswith('.dll')])
        except OSError:
            count = 0
        lines.append(f'gma._lib currently contains {count} DLL(s), '
                     f'{_EXPECTED_DLLS} expected. Check the directory '
                     'integrity and the Visual C++ runtime.')

    lines += ['',
              'How to fix:',
              '  1) Put "import gma" on the first line of your script, '
              'before hashlib / matplotlib.pyplot / h5py.',
              '  2) If h5py is required, run that part in a separate process.',
              '  3) Set GMA_DLL_DIAG=0 to disable this diagnostic '
              'and receive the original exception.']
    return ImportError('\n'.join(lines))
