"""A VM that already has a snapshot of its own: the backup must read the disk the
hvbackup snapshot points at, never that disk's parent. Reading the parent backed up the
VM as of its previous snapshot for weeks while every run said done."""
from types import SimpleNamespace as NS

from hvbackup.providers import vmware


def _disk(file, parent=None):
    return NS(backing=NS(fileName=file, parent=NS(fileName=parent) if parent else None))


def test_no_prior_snapshot_reads_the_base_disk():
    assert vmware.snapshot_disk_file(_disk('[ds] vm/vm.vmdk')) == '[ds] vm/vm.vmdk'


def test_prior_snapshot_reads_the_newest_delta_not_its_parent():
    d = _disk('[ds] vm/vm-000001.vmdk', parent='[ds] vm/vm.vmdk')
    assert vmware.snapshot_disk_file(d) == '[ds] vm/vm-000001.vmdk'


def test_deep_chain_reads_the_snapshot_disk():
    d = _disk('[ds] gitlab/gitlab-000005.vmdk', parent='[ds] gitlab/gitlab-000004.vmdk')
    assert vmware.snapshot_disk_file(d) == '[ds] gitlab/gitlab-000005.vmdk'


def _stats(read_chunks, stored, kind='incremental'):
    return {'bytes_read': read_chunks * 4 * 2**20, 'bytes_stored': stored, 'kind': kind}


def test_running_vm_incremental_with_nothing_new_is_suspect():
    assert vmware.is_suspect(_stats(1277, 0), powered_off=False, chunk_size=4 * 2**20)


def test_not_suspect_when_data_was_stored_small_off_or_full():
    cs = 4 * 2**20
    assert not vmware.is_suspect(_stats(1277, 1), powered_off=False, chunk_size=cs)
    assert not vmware.is_suspect(_stats(3, 0), powered_off=False, chunk_size=cs)
    assert not vmware.is_suspect(_stats(1277, 0), powered_off=True, chunk_size=cs)
    assert not vmware.is_suspect(_stats(1277, 0, kind='full'), powered_off=False, chunk_size=cs)
