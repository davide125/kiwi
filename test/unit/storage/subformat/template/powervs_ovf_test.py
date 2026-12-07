from lxml import etree

from kiwi.storage.subformat.template.powervs_ovf import PowerVsOvfTemplate


class TestPowerVsOvfTemplate:
    def setup(self):
        self.ovf_template = PowerVsOvfTemplate()

    def setup_method(self, cls):
        self.setup()

    def test_ovf_parameters(self):
        args = {
            'image_name': 'some-disk-image.ppc64le-1.2.3',
            'image_description': 'Some test image',
            'os_id': 84,
            'disk_file': 'some-disk-image.ppc64le-1.2.3-disk.raw',
            'disk_file_size': 5368709120,
            'disk_capacity': 128849018880,
        }
        ovf_file = self.ovf_template.get_template().substitute(args)
        ovf = etree.fromstring(ovf_file.encode())
        namespaces = {
            'ovf': 'http://schemas.dmtf.org/ovf/envelope/1',
            'rasd': 'http://schemas.dmtf.org/wbem/wscim/1/cim-schema/2/'
            'CIM_ResourceAllocationSettingData',
            'ibmpvc': 'ibmpvc',
        }

        def xpath(expression):
            return ovf.xpath(expression, namespaces=namespaces)

        assert xpath('ovf:References/ovf:File/@href') == [args['disk_file']]
        assert xpath('ovf:References/ovf:File/@size') == [
            str(args['disk_file_size'])
        ]
        assert xpath('ovf:DiskSection/ovf:Disk/@capacity') == [
            str(args['disk_capacity'])
        ]
        assert xpath('ovf:DiskSection/ovf:Disk/@capacityAllocationUnits') == [
            'byte'
        ]
        assert xpath('//ovf:Name/text()') == [
            args['image_name'],
            args['image_name'],
        ]
        assert xpath('//ovf:OperatingSystemSection/@ovf:id') == [
            str(args['os_id'])
        ]
        assert xpath('//ovf:OperatingSystemSection/ovf:Description/text()') == [
            args['image_description']
        ]
        assert xpath('//ibmpvc:architecture/text()') == ['ppc64le']
        assert xpath('//rasd:ElementName/text()') == [args['disk_file']]
        assert xpath('//ibmpvc:boot/text()') == ['True']
