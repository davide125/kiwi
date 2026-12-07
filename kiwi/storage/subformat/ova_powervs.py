# Copyright (c) 2026 Davide Cavalca.  All rights reserved.
#
# This file is part of kiwi.
#
# kiwi is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# kiwi is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with kiwi.  If not, see <http://www.gnu.org/licenses/>
#
import math
import os
from xml.sax.saxutils import escape

# project
from kiwi.utils.temporary import Temporary
from kiwi.command import Command
from kiwi.storage.subformat.base import DiskFormatBase
from kiwi.storage.subformat.template.powervs_ovf import PowerVsOvfTemplate
from kiwi.archive.tar import ArchiveTar
from kiwi.system.result import Result

from kiwi.exceptions import KiwiFormatSetupError, KiwiTemplateError


class DiskFormatOvaPowerVs(DiskFormatBase):
    """
    **Create ova disk format for IBM Cloud Power Virtual Server**
    """

    # OVF operating system id for the guestOS names of the machine
    # section. The ids are CIM operating system types. PowerVS reports
    # an image with id 79 or 80 as rhel and an image with id 84 as sles.
    # Id 80 is the one coreos-assembler and pvsadm use for CoreOS. The
    # ids of a generic Linux are rejected by the image import of PowerVS
    os_ids = {'rhel': 79, 'coreos': 80, 'sles': 84}

    def post_init(self, custom_args: dict) -> None:
        """
        PowerVS ova disk format post initialization method

        The OVF descriptor of the archive describes a ppc64le
        system, other architectures are rejected. The operating
        system type of the descriptor is selected by the guestOS
        attribute of the machine section and defaults to rhel

        :param dict custom_args: unused
        """
        if self.arch != 'ppc64le':
            raise KiwiFormatSetupError(
                f'ovftype powervs requires ppc64le, got {self.arch}'
            )
        guest_os = 'rhel'
        machine_setup = self.xml_state.get_build_type_machine_section()
        if machine_setup and machine_setup.get_guestOS():
            guest_os = machine_setup.get_guestOS()
        if guest_os not in self.os_ids:
            raise KiwiFormatSetupError(
                'guestOS {0} not supported for ovftype powervs, '
                'use one of: {1}'.format(guest_os, ', '.join(self.os_ids))
            )
        self.os_id = self.os_ids[guest_os]
        self.image_format = 'ova.gz'

    def create_image_format(self) -> None:
        """
        Create PowerVS ova disk format

        The ova is a gzip compressed tar archive which contains the
        OVF descriptor followed by the raw disk image. The layout
        is the same as the one of the PowerVS images created by
        coreos-assembler
        """
        temp_image_dir = Temporary(
            prefix='kiwi_powervs_subformat.', path=self.target_dir
        ).new_dir()
        image_name = os.path.splitext(os.path.basename(self.diskname))[0]
        disk_file = f'{image_name}-disk.raw'
        disk_file_size = os.path.getsize(self.diskname)
        image_description = escape(
            self.xml_state.get_description_section().specification
        )

        # The name of the descriptor is fixed. coreos-assembler as well
        # as pvsadm name it coreos.ovf independent of the distribution
        ovf_file = 'coreos.ovf'
        ovf_template = PowerVsOvfTemplate().get_template()
        try:
            with open(temp_image_dir.name + '/' + ovf_file, 'w') as ovf:
                ovf.write(
                    ovf_template.substitute(
                        {
                            'image_name': image_name,
                            'image_description': image_description,
                            'os_id': self.os_id,
                            'disk_file': disk_file,
                            'disk_file_size': disk_file_size,
                            'disk_capacity': self._get_disk_capacity(
                                disk_file_size
                            ),
                        }
                    )
                )
        except Exception as issue:
            raise KiwiTemplateError(f'{type(issue).__name__}: {format(issue)}')

        Command.run(
            ['cp', self.diskname, temp_image_dir.name + '/' + disk_file]
        )

        # The '.gz' suffix is appended by the archive creation method.
        # The descriptor must be the first file in the archive
        archive = ArchiveTar(
            filename=self.get_target_file_path_for_format('ova'),
            file_list=[ovf_file, disk_file],
        )
        archive.create_gnu_gzip_compressed(temp_image_dir.name)

    def store_to_result(self, result: Result) -> None:
        """
        Store result file of the PowerVS ova format conversion into
        the provided result instance. In this case compression is
        unwanted because the ova is already created as a compressed
        archive

        :param object result: Instance of Result
        """
        result.add(
            key='disk_format_image',
            filename=self.get_target_file_path_for_format(self.image_format),
            use_for_bundle=True,
            compress=False,
            shasum=True,
        )

    @staticmethod
    def _get_disk_capacity(disk_file_size: int) -> int:
        """
        Provide the disk capacity to set in the OVF descriptor

        The disk capacity is the size of the boot volume created
        for an instance of the image. PowerVS offers no option to
        select another size when an instance is deployed. Therefore
        the capacity is set to 120G, same as in the images created
        by coreos-assembler and pvsadm. Only if the disk is bigger
        than that, the capacity is the disk size rounded up to the
        next GiB

        :param int disk_file_size: size of the raw disk in bytes

        :return: disk capacity in bytes

        :rtype: int
        """
        gibibyte = 1024**3
        return max(
            120 * gibibyte, math.ceil(disk_file_size / gibibyte) * gibibyte
        )
