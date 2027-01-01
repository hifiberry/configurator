#!/usr/bin/env python3

import subprocess
import ipaddress
import json
import netifaces
import sys
import argparse
import logging
from typing import Any, List, Dict, Optional, Tuple

PROGRAM = 'hifiberry-smb'

# Set up logging
logger = logging.getLogger(__name__)

def setup_logging(verbose=False, quiet=False):
    """Configure logging based on verbosity level."""
    if quiet:
        log_level = logging.WARNING
    elif verbose:
        log_level = logging.DEBUG
    else:
        log_level = logging.INFO
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers if any
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler that sends to stderr
    console_handler = logging.StreamHandler(stream=sys.stderr)
    console_handler.setLevel(log_level)
    
    # Create formatter and add it to the handler
    if verbose:
        formatter = logging.Formatter('%(levelname)s: %(message)s')
    else:
        formatter = logging.Formatter('%(message)s')
    
    console_handler.setFormatter(formatter)
    
    # Add handler to logger
    root_logger.addHandler(console_handler)

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='SMB/CIFS client tools')
    
    # Add common authentication arguments
    parser.add_argument('-u', '--user', help='Username for authentication')
    parser.add_argument('-p', '--password', help='Password for authentication')
    parser.add_argument('-c', '--credentials', help='Path to credentials file')
    
    # Add verbosity arguments
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable verbose output')
    parser.add_argument('-q', '--quiet', action='store_true', help='Suppress non-essential output')
    
    # Add mutually exclusive command arguments
    command_group = parser.add_mutually_exclusive_group(required=True)
    command_group.add_argument('--list-file-servers', action='store_true',
                              help='List all SMB file servers on the network')
    command_group.add_argument('--check-connect', metavar='SERVER',
                              help='Test connection to specified server')
    command_group.add_argument('--detect-version', metavar='SERVER',
                              help='Detect SMB version of specified server')
    command_group.add_argument('--list-shares', metavar='SERVER',
                              help='List shares on specified server')
    
    # Add format argument for list-shares
    parser.add_argument('--long', action='store_true',
                        help='Use detailed format when listing shares')
    
    return parser.parse_args()

def get_local_networks() -> List[Tuple[ipaddress.IPv4Network, str]]:
    """Get all directly connected networks."""
    networks = []
    
    for interface in netifaces.interfaces():
        addrs = netifaces.ifaddresses(interface)
        
        # Check for IPv4 addresses
        if netifaces.AF_INET in addrs:
            for addr in addrs[netifaces.AF_INET]:
                if 'addr' in addr and 'netmask' in addr:
                    ip = addr['addr']
                    netmask = addr['netmask']
                    
                    # Create network object
                    try:
                        ip_obj = ipaddress.IPv4Address(ip)
                        netmask_obj = ipaddress.IPv4Address(netmask)
                        # Calculate prefix length from netmask
                        prefix_len = bin(int(netmask_obj)).count('1')
                        network = ipaddress.IPv4Network(f"{ip}/{prefix_len}", strict=False)
                        networks.append((network, interface))
                    except (ValueError, AttributeError):
                        continue
    
    return networks


def _login(username: Optional[str], password: Optional[str],
           credentials_file: Optional[str]) -> Optional[str]:
    """The login in the format of a mount.cifs credentials file."""
    if credentials_file:
        with open(credentials_file, encoding='utf-8') as f:
            return f.read()
    if not username:
        return None
    if any(c in username + (password or '') for c in '\r\n'):
        raise ValueError("Line breaks are not allowed in a login")
    return f"username={username}\npassword={password or ''}\n"


def _smb(*args: str, login: Optional[str] = None) -> Tuple[Dict[str, Any], Optional[str]]:
    """
    Run hifiberry-smb.

    The login goes through standard input: every user can see a command line.

    Returns:
        Tuple of (answer, error message or None)
    """
    cmd = [PROGRAM, *args] + (['--login'] if login is not None else [])
    logger.debug(f"Running command: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, input=login or '', capture_output=True,
                                encoding='utf-8', timeout=25)
        answer = json.loads(result.stdout)
    except FileNotFoundError:
        logger.error(f"{PROGRAM} command not found. Please install the {PROGRAM} package.")
        return {}, f"{PROGRAM} command not found"
    except subprocess.TimeoutExpired:
        return {}, "The search for network shares timed out"
    except (OSError, ValueError) as e:
        logger.error(f"{PROGRAM} failed: {e}")
        return {}, f"{PROGRAM} failed"
    if 'error' in answer:
        logger.debug(f"{PROGRAM}: {answer['error']}")
        return {}, answer['error']['message']
    return answer, None


def list_all_servers() -> List[Dict[str, Any]]:
    """List all SMB file servers on the directly connected networks."""
    answer, error = _smb('servers')
    if error:
        raise RuntimeError(error)
    networks = get_local_networks()
    servers = []
    for found in answer['servers']:
        address = ipaddress.IPv4Address(found['ip'])
        network, interface = next(
            ((str(n), i) for n, i in networks if address in n), ('', ''))
        servers.append({
            'ip': found['ip'],
            'name': found['name'],
            'hostname': found['name'],
            'workgroup': found['workgroup'],
            'is_file_server': True,
            'services': ['File Server'],
            'local_network': network,
            'interface': interface,
        })
    logger.info(f"Found {len(servers)} file servers on local networks.")
    return servers


def _shares(server: str, username: Optional[str], password: Optional[str],
            credentials_file: Optional[str]) -> Tuple[Dict[str, Any], Optional[str]]:
    # It would be taken for an option.
    if server.startswith('-'):
        return {}, f"Server {server} not found"
    try:
        login = _login(username, password, credentials_file)
    except (OSError, ValueError) as e:
        return {}, str(e)
    return _smb('shares', server, login=login)


def check_smb_connection(server: str, username: Optional[str] = None, password: Optional[str] = None,
                        credentials_file: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """
    Check if the shares of a server can be listed with the given credentials,
    or as a guest without them.

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    _, error = _shares(server, username, password, credentials_file)
    return error is None, error


def list_smb_shares(server: str, username: Optional[str] = None, password: Optional[str] = None,
                   credentials_file: Optional[str] = None) -> Tuple[List[Dict[str, str]], str]:
    """
    List available shares on the specified SMB server.

    Returns:
        Tuple of (list of dictionaries containing share information,
        "SMB2", "SMB3" or "Unknown")
    """
    answer, error = _shares(server, username, password, credentials_file)
    if error:
        logger.warning(f"Cannot list the shares of {server}: {error}")
        return [], "Unknown"
    return [{'name': share['name'], 'type': 'Disk', 'comment': share['comment']}
            for share in answer['shares']], answer['version']


def main():
    """Main function to run when script is executed directly."""
    args = parse_arguments()
    
    # Configure logging based on verbosity
    setup_logging(args.verbose, args.quiet)
    
    # Check authentication parameters
    if args.password and not args.user:
        logger.error("Password provided without username (--password requires --user)")
        sys.exit(1)
    
    if args.list_file_servers:
        try:
            servers = list_all_servers()
        except RuntimeError as e:
            logger.error(e)
            sys.exit(1)

        # Display only file servers with minimal information
        file_servers = [server for server in servers if server.get('is_file_server', False)]
        
        if file_servers:
            for server in file_servers:
                hostname = server['hostname'] if server['hostname'] else server.get('workgroup', '')
                print(f"{server['ip']}\t{hostname}")
        # No else clause - don't print anything if no file servers found
    
    elif args.check_connect:
        server = args.check_connect
        
        # Try connection
        success, error_msg = check_smb_connection(server, args.user, args.password, args.credentials)
        
        # Output result (to stdout for potential script integration)
        if success:
            print("Connection successful")
            sys.exit(0)
        else:
            print(f"Connection failed: {error_msg}" if error_msg else "Connection failed")
            sys.exit(1)
    
    elif args.detect_version:
        server = args.detect_version
        
        # Detect SMB version
        _, version = list_smb_shares(server, args.user, args.password, args.credentials)
        
        # Print result
        print(f"SMB Version: {version}")
        
        # Exit with success if version was detected, otherwise error
        if version != "Unknown":
            sys.exit(0)
        else:
            logger.error(f"Could not detect SMB version for {server}")
            sys.exit(1)
    
    elif args.list_shares:
        server = args.list_shares
        
        shares, _ = list_smb_shares(server, args.user, args.password, args.credentials)
        
        if shares:
            # Print shares in the requested format (no longer printing SMB version)
            for share in shares:
                share_name = share['name']
                
                if args.long:
                    # Detailed format with comment
                    share_comment = share.get('comment', '')
                    print(f"{share_name};{share_comment}")
                else:
                    # Simple format, just the share name
                    print(share_name)
        else:
            # If no shares found or couldn't connect
            logger.warning(f"No accessible shares found on {server}")
            sys.exit(1)
    
    # Additional commands will be handled here

if __name__ == "__main__":
    main()
