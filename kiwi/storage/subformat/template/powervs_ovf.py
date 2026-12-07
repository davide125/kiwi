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

from string import Template


class PowerVsOvfTemplate:
    """
    **Generate an OVF file template for IBM Cloud Power Virtual Server**

    This class provides a template for the OVF descriptor that is
    embedded inside of the OVA archive imported by IBM Cloud Power
    Virtual Server (PowerVS). The template follows the descriptor
    coreos-assembler creates for the Fedora CoreOS PowerVS images,
    see src/powervs-template.xml in
    https://github.com/coreos/coreos-assembler
    """

    def __init__(self) -> None:
        # note: the OS ID is selected by the caller, coreos-assembler
        # sets it to 80
        self.OVF_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<ovf:Envelope xmlns:ovf="http://schemas.dmtf.org/ovf/envelope/1" xmlns:rasd="http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/CIM_ResourceAllocationSettingData" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <ovf:References>
    <ovf:File href="${disk_file}" id="file1" size="${disk_file_size}"/>
  </ovf:References>
  <ovf:DiskSection>
    <ovf:Info>Disk Section</ovf:Info>
    <ovf:Disk capacity="${disk_capacity}" capacityAllocationUnits="byte" diskId="disk1" fileRef="file1"/>
  </ovf:DiskSection>
  <ovf:VirtualSystemCollection>
    <ovf:VirtualSystem ovf:id="vs0">
      <ovf:Name>${image_name}</ovf:Name>
      <ovf:Info></ovf:Info>
      <ovf:ProductSection>
        <ovf:Info/>
        <ovf:Product/>
      </ovf:ProductSection>
      <ovf:OperatingSystemSection ovf:id="${os_id}">
        <ovf:Info/>
        <ovf:Description>${image_description}</ovf:Description>
        <ns0:architecture xmlns:ns0="ibmpvc">ppc64le</ns0:architecture>
      </ovf:OperatingSystemSection>
      <ovf:VirtualHardwareSection>
        <ovf:Info>Storage resources</ovf:Info>
        <ovf:Item>
          <rasd:Description>Temporary clone for export</rasd:Description>
          <rasd:ElementName>${disk_file}</rasd:ElementName>
          <rasd:HostResource>ovf:/disk/disk1</rasd:HostResource>
          <rasd:InstanceID>1</rasd:InstanceID>
          <rasd:ResourceType>17</rasd:ResourceType>
          <ns1:boot xmlns:ns1="ibmpvc">True</ns1:boot>
        </ovf:Item>
      </ovf:VirtualHardwareSection>
    </ovf:VirtualSystem>
    <ovf:Info/>
    <ovf:Name>${image_name}</ovf:Name>
  </ovf:VirtualSystemCollection>
</ovf:Envelope>
"""

    def get_template(self) -> Template:
        """
        Return the actual ovf template. The following values must be
        substituted:

        - ``image_name``: the name of the image
        - ``image_description``: a description of the image
        - ``disk_file``: name of the raw disk file inside of the archive
        - ``disk_file_size``: size of the raw disk file in bytes
        - ``disk_capacity``: size of the boot volume in bytes
        """
        return Template(self.OVF_TEMPLATE)
