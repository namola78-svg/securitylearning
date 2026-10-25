"""Authored event model; never a kernel scheduler or measured process trace."""
TRANSITIONS={('READY','dispatch'):'RUNNING',('RUNNING','preempt'):'READY',('RUNNING','start_io'):'WAITING',('WAITING','io_complete'):'READY',('RUNNING','finish'):'TERMINATED'}

def trace(initial,events):
    if initial not in {'READY','RUNNING','WAITING','TERMINATED'}:raise ValueError('UNKNOWN_INITIAL_STATE')
    states=[initial]
    for index,event in enumerate(events):
        next_state=TRANSITIONS.get((states[-1],event))
        if next_state is None:return {'accepted':False,'states':states,'rejectedEventIndex':index,'error':'NO_TRANSITION'}
        states.append(next_state)
    return {'accepted':True,'states':states,'rejectedEventIndex':None,'error':None}
