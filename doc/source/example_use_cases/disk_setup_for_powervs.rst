.. _setup_for_powervs:

Image Description for IBM Cloud Power Virtual Server
====================================================

.. sidebar:: Abstract

   This page provides further information for handling
   IBM Cloud Power Virtual Server images built with {kiwi}
   and references the following articles:

   * :ref:`simple_disk`

A virtual disk image that can be imported as a boot image into
IBM Cloud Power Virtual Server (PowerVS) has to comply with the
following constraints:

* The image must be built for the `ppc64le` architecture.
* The image must be provided as an OVA archive.
* {kiwi} type must be an expandable disk.

To meet these requirements, update the {kiwi} image
description as follows:

1. Image Type definition

   The OVA archive for PowerVS is selected by the `ova` format together
   with the `powervs` OVF type of the `machine` element.

   The size of the boot volume of an instance is taken from the image,
   PowerVS offers no option to select another size when an instance is
   deployed. For this reason {kiwi} sets the size of the boot volume
   to 120G, independent of the size of the disk image. This is the same
   size as used by the `pvsadm` and `coreos-assembler` tools. Only if
   the disk image is bigger than 120G, the size of the boot volume is
   the size of the disk image rounded up to the next gigabyte. To make
   use of the boot volume, the image must be expanded to its size on
   first boot. It is suggested to let {kiwi}'s OEM boot code take over
   that task.

   The operating system type of the image is selected by the `guestOS`
   attribute of the `machine` element. PowerVS distinguishes between
   Red Hat Enterprise Linux and SUSE Linux Enterprise Server images.
   An image which is described as a generic Linux is rejected by the
   import. The following values are supported:

   `rhel`
     Red Hat Enterprise Linux. As there is no generic Linux type, use
     this value also for other distributions, for example Fedora or
     CentOS. This is the default.

   `coreos`
     Fedora CoreOS or Red Hat Enterprise Linux CoreOS. PowerVS reports
     such an image as Red Hat Enterprise Linux.

   `sles`
     SUSE Linux Enterprise Server.

   Update the oem image type setup as follows:

   .. code:: xml

      <type image="oem"
            filesystem="xfs"
            firmware="ofw"
            format="ova">
        <bootloader name="grub2" timeout="1"/>
        <oemconfig>
            <oem-resize>true</oem-resize>
        </oemconfig>
        <machine ovftype="powervs" guestOS="rhel"/>
      </type>

An image built with the above setup results in the file
:file:`{exc_image_base_name}.ppc64le-{exc_image_version}.ova.gz`.
This is a gzip compressed tar archive which contains the OVF
descriptor :file:`coreos.ovf` followed by the raw disk image. The
archive can be uploaded to an IBM Cloud Object Storage bucket and
imported from there as a boot image.

.. note::

   `coreos-assembler`, which creates the Fedora CoreOS images for
   PowerVS, replaces all dots in the name of the uploaded object except
   for the ones of the :file:`.ova.gz` extension, because the import
   does not tolerate them. The file name created by {kiwi} contains
   dots. A name without dots can be created by
   :command:`kiwi-ng result bundle` with a `bundle_format` such as
   `%N-%A-%M-%m-%p`, see :ref:`result_bundle_format`.
