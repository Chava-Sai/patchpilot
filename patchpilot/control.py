"""Cooperative cancellation stored separately from replaceable run snapshots."""
import time

class RepairCancelled(Exception):
    pass


def requested(identifier):
    from .server import connect
    with connect() as con:
        row = con.execute('SELECT cancel_requested FROM run_control WHERE run_id=?', (identifier,)).fetchone()
    return bool(row and row[0])


def cancel(identifier):
    import json
    from .server import connect
    with connect() as con:
        row = con.execute('SELECT data FROM runs WHERE id=?', (identifier,)).fetchone()
        if not row:
            raise ValueError('Attempt not found')
        run = json.loads(row[0])
        if run['status'] not in ('queued','running'):
            raise ValueError('Only queued or running attempts can be cancelled')
        con.execute('INSERT OR REPLACE INTO run_control VALUES (?,?,?)', (identifier,1,time.time()))
    return {'id':identifier,'cancel_requested':True,'scope':'cooperative; finishes the current bounded model or test operation'}
