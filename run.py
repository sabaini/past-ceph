#! /usr/bin/env python3

import argparse
import os
import socket
import subprocess
import sys
import traceback

TYPES = ('read',)

def _make_output_file():
  cwd = os.getcwd()
  name = 'results-%d.json' % os.getpid()
  return os.path.join(cwd, name)

def _fixup_hosts(spec):
  def _fixup_single(host):
    if host.startswith('['):
      # Assume it's an ipv6 host
      return host

    idx = host.find(':')
    if idx < 0:
      extra = ''
    else:
      extra = host[idx:]
      host = host[:idx]

    try:
      socket.inet_pton(socket.AF_INET, host)
      # Use ipv4 over ipv6
      return '::ffff:' + host + extra
    except Exception:
      # ipv6 or hostname
      return host

  spl = spec.split(',')
  return ','.join(_fixup_single(h) for h in spec.split(','))


def run_other(parser, args, file):
  print ('Invalid type specified: %s' % args.type)
  print ('Choose one of: %s' % TYPES)
  sys.exit(0)


def run_read(parser, args, file):
  cmd_args = [os.path.join(args.warp_path, 'warp'), 'get']
  cmd_args.extend(['--concurrent', str(args.concurrent)])
  cmd_args.extend(['--duration', args.duration])
  hosts = _fixup_hosts(args.hosts)
  cmd_args.extend(['--host', hosts])

  if args.use_existing:
    cmd_args.append('--list-existing')
  if args.num_objs:
    cmd_args.extend(['--objects', str(args.num_objs)])
  if args.obj_size:
    cmd_args.extend(['--obj.size', str(args.obj_size)])
  if args.secret_key:
    cmd_args.extend(['--secret-key', args.secret_key])
  if args.access_key:
    cmd_args.extend(['--access-key', args.access_key])

  cmd_args.extend(['--benchdata', file.name])
  subprocess.call(cmd_args,
                  stdout=subprocess.DEVNULL,
                  #stderr=subprocess.DEVNULL)
                  )

def main ():
  parser = argparse.ArgumentParser(
      description='Performance and stress testing for Ceph')

  parser.add_argument(
    'type',
    default='read',
    help='Type of test to run')

  parser.add_argument(
    'hosts',
    help='Comma-separated list of hosts to run the test on')

  parser.add_argument(
    '--warp-path',
    default='./',
    help='Directory where the Warp binary is located')

  parser.add_argument(
    '--duration',
    default='1m',
    help='Duration of the test')

  parser.add_argument(
    '--concurrent',
    type=int,
    default=20,
    help='Number of parallel jobs to run for the test')

  parser.add_argument(
    '--use-existing',
    action='store_true',
    help='Do not upload objects; use existing ones')

  parser.add_argument(
    '--access-key',
    help='Access key for the S3 endpoint')

  parser.add_argument(
    '--secret-key',
    help='Secret key for the S3 endpoint')

  parser.add_argument(
    '--num-objs',
    type=int,
    help='Number of objects to upload for the test')

  parser.add_argument(
    '--obj-size',
    help='Size of objects to upload')

  table = {
    'read': run_read,
  }

  args = parser.parse_args()
  fn = table.get(args.type, run_other)

  with open(_make_output_file(), 'w') as file:
    try:
      fn(parser, args, file)
      print('Output was directed to file %s' % file.name)
    except Exception:
      traceback.print_exc()
      os.remove(file.name)

if __name__ == '__main__':
  main()
