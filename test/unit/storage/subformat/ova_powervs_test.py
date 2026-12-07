from unittest.mock import patch, call, mock_open, Mock
from pytest import raises

from kiwi.defaults import Defaults
from kiwi.storage.subformat.ova_powervs import DiskFormatOvaPowerVs
from kiwi.storage.subformat.template.powervs_ovf import PowerVsOvfTemplate

import kiwi

from kiwi.exceptions import KiwiFormatSetupError, KiwiTemplateError


class TestDiskFormatOvaPowerVs:
    def setup(self):
        Defaults.set_platform_name('ppc64le')
        xml_data = Mock()
        xml_data.get_name = Mock(return_value='some-disk-image')
        self.xml_state = Mock()
        self.xml_state.xml_data = xml_data
        self.xml_state.get_image_version = Mock(return_value='1.2.3')
        description = Mock()
        description.specification = 'Some <test> image'
        self.xml_state.get_description_section = Mock(return_value=description)
        self.machine_setup = Mock()
        self.machine_setup.get_guestOS = Mock(return_value=None)
        self.xml_state.get_build_type_machine_section = Mock(
            return_value=self.machine_setup
        )
        self.runtime_config = Mock()
        kiwi.storage.subformat.base.RuntimeConfig = Mock(
            return_value=self.runtime_config
        )
        self.disk_format = DiskFormatOvaPowerVs(
            self.xml_state, 'root_dir', 'target_dir'
        )

    def setup_method(self, cls):
        self.setup()

    def test_post_init_unsupported_architecture(self):
        Defaults.set_platform_name('x86_64')
        with raises(KiwiFormatSetupError):
            DiskFormatOvaPowerVs(self.xml_state, 'root_dir', 'target_dir')

    def test_post_init_default_guest_os(self):
        assert self.disk_format.os_id == 79

    def test_post_init_no_machine_section(self):
        self.xml_state.get_build_type_machine_section.return_value = None
        disk_format = DiskFormatOvaPowerVs(
            self.xml_state, 'root_dir', 'target_dir'
        )
        assert disk_format.os_id == 79

    def test_post_init_guest_os(self):
        for guest_os, os_id in [('rhel', 79), ('coreos', 80), ('sles', 84)]:
            self.machine_setup.get_guestOS.return_value = guest_os
            disk_format = DiskFormatOvaPowerVs(
                self.xml_state, 'root_dir', 'target_dir'
            )
            assert disk_format.os_id == os_id

    def test_post_init_unsupported_guest_os(self):
        self.machine_setup.get_guestOS.return_value = 'suse'
        with raises(KiwiFormatSetupError):
            DiskFormatOvaPowerVs(self.xml_state, 'root_dir', 'target_dir')

    def test_store_to_result(self):
        result = Mock()
        self.disk_format.store_to_result(result)
        result.add.assert_called_once_with(
            compress=False,
            filename='target_dir/some-disk-image.ppc64le-1.2.3.ova.gz',
            key='disk_format_image',
            shasum=True,
            use_for_bundle=True,
        )

    @patch('os.path.getsize')
    @patch('kiwi.storage.subformat.ova_powervs.Command.run')
    @patch('kiwi.storage.subformat.ova_powervs.ArchiveTar')
    @patch('kiwi.storage.subformat.ova_powervs.Temporary')
    def test_create_image_format(
        self, mock_Temporary, mock_ArchiveTar, mock_Command_run, mock_getsize
    ):
        mock_Temporary.return_value.new_dir.return_value.name = 'tmpdir'
        mock_getsize.return_value = 5368709120
        archive = Mock()
        mock_ArchiveTar.return_value = archive

        m_open = mock_open()
        with patch('builtins.open', m_open, create=True):
            self.disk_format.create_image_format()

        mock_getsize.assert_called_once_with(
            'target_dir/some-disk-image.ppc64le-1.2.3.raw'
        )
        assert m_open.call_args_list == [call('tmpdir/coreos.ovf', 'w')]
        assert m_open.return_value.write.call_args_list == [
            call(
                PowerVsOvfTemplate()
                .get_template()
                .substitute(
                    {
                        'image_name': 'some-disk-image.ppc64le-1.2.3',
                        'image_description': 'Some &lt;test&gt; image',
                        'os_id': 79,
                        'disk_file': 'some-disk-image.ppc64le-1.2.3-disk.raw',
                        'disk_file_size': 5368709120,
                        'disk_capacity': 128849018880,
                    }
                )
            )
        ]
        mock_Command_run.assert_called_once_with(
            [
                'cp',
                'target_dir/some-disk-image.ppc64le-1.2.3.raw',
                'tmpdir/some-disk-image.ppc64le-1.2.3-disk.raw',
            ]
        )
        mock_ArchiveTar.assert_called_once_with(
            filename='target_dir/some-disk-image.ppc64le-1.2.3.ova',
            file_list=[
                'coreos.ovf',
                'some-disk-image.ppc64le-1.2.3-disk.raw',
            ],
        )
        archive.create_gnu_gzip_compressed.assert_called_once_with('tmpdir')

    @patch('os.path.getsize')
    @patch('kiwi.storage.subformat.ova_powervs.Temporary')
    @patch.object(PowerVsOvfTemplate, 'get_template')
    def test_create_image_format_template_error(
        self, mock_get_template, mock_Temporary, mock_getsize
    ):
        mock_Temporary.return_value.new_dir.return_value.name = 'tmpdir'
        mock_getsize.return_value = 5368709120
        template = Mock()
        template.substitute.side_effect = Exception
        mock_get_template.return_value = template
        with patch('builtins.open'):
            with raises(KiwiTemplateError):
                self.disk_format.create_image_format()

    def test_get_disk_capacity(self):
        gibibyte = 1024**3
        # disk smaller than the default boot volume size
        assert self.disk_format._get_disk_capacity(5 * gibibyte) == (
            120 * gibibyte
        )
        # disk bigger than the default boot volume size
        assert self.disk_format._get_disk_capacity(200 * gibibyte) == (
            200 * gibibyte
        )
        # disk bigger than the default boot volume size, not GiB aligned
        assert self.disk_format._get_disk_capacity(200 * gibibyte + 1) == (
            201 * gibibyte
        )
