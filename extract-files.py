#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import os
from functools import partial

import extract_utils.tools

extract_utils.tools.DEFAULT_PATCHELF_VERSION = '0_17_2'

from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.tools import patchelf_version_path_map
from extract_utils.utils import run_cmd

namespace_imports = [
    'device/xiaomi/msm8998-common',
    'hardware/qcom-caf/common/libqti-perfd-client',
    'vendor/xiaomi/msm8998-common',
]

_ion_legacy_symbol_map = {
    'open': 'ion_legacy_open',
    '__open_2': 'ion_legacy_open_2',
    'ioctl': 'ion_legacy_ioctl',
}


def _rename_ion_legacy_symbols(
    syms: tuple[str, ...],
    ctx,
    file,
    file_path: str,
    tmp_dir: str | None = None,
    *args,
    **kwargs,
):
    map_path = os.path.join(tmp_dir, 'ion_legacy_syms.txt')
    with open(map_path, 'w') as f:
        for sym in syms:
            f.write(f'{sym} {_ion_legacy_symbol_map[sym]}\n')
    run_cmd(
        [
            patchelf_version_path_map['0_18'],
            '--rename-dynamic-symbols',
            map_path,
            file_path,
        ]
    )


def _ion_legacy_blob_fixup(syms: tuple[str, ...]) -> blob_fixup:
    fixup = blob_fixup()
    for sym in syms:
        fixup.clear_symbol_version(sym)
    fixup.add_needed('libion_dmaheap.so')
    return fixup.call(partial(_rename_ion_legacy_symbols, syms))


blob_fixups: blob_fixups_user_type = {
    'vendor/etc/sensors/hals.conf': blob_fixup()
        .regex_replace('sensors.elliptic.so\n', ''),
    'vendor/lib64/libgf_ca.so': _ion_legacy_blob_fixup(('__open_2', 'ioctl')),
    'vendor/lib64/libgf_hal.so': blob_fixup()
        .remove_needed('libpowermanager.so'),
    'vendor/lib64/hw/fingerprint.fpc.msm8998.so': _ion_legacy_blob_fixup(
        ('open', '__open_2', 'ioctl')
    ),
}  # fmt: skip

module = ExtractUtilsModule(
    'sagit',
    'xiaomi',
    blob_fixups=blob_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device_with_common(
        module, 'msm8998-common', module.vendor
    )
    utils.run()
