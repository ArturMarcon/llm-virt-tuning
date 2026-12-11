<!-- Context block prepended to every prompt (P1-P4). Hardware and software
     versions follow the benchmark testbed of Marcon et al. (UCC 2026). -->
I manage a dual-socket Linux server used for HPC workloads. Its configuration is:

- Server: Dell PowerEdge R720
- CPU: 2 sockets, Intel Xeon E5-2650 v2 (Ivy Bridge), 16 physical cores / 32 hardware threads in total, 40 MiB L3 cache
- Memory: 128 GB DDR3-1600, 2 NUMA nodes (one per socket)
- Storage: a single RAID0 array of two 300 GB 15K RPM SAS disks (PERC H710 controller), shared by all workloads
- Network: 1 Gbps Ethernet
- Operating system: Ubuntu Server 24.04 LTS, Linux kernel 6.8.0, cgroups v2
- Virtualization options available: Docker 29.1.3, Podman 4.9.3, LXC 5.0.3 LTS, KVM with QEMU 8.2.2 managed by libvirt 10.0.0 (virtio-blk, virtio-net with vhost-net)
- Workloads: HPC benchmarks built with GCC 13.2, OpenMPI, and OpenMP-threaded OpenBLAS: HPL/LINPACK (CPU-bound, MPI ranks with OpenBLAS threads), STREAM (memory-bandwidth-bound, OpenMP), and the NAS Parallel Benchmarks (OpenMP, class C)
