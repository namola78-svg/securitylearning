"""Authored single-CPU/no-I/O/no-overhead model, never an OS scheduler."""
from fractions import Fraction


def schedule(jobs,policy,quantum=None):
    if policy not in {'FCFS','RR'}:raise ValueError('UNKNOWN_POLICY')
    if policy=='RR' and (type(quantum) is not int or not 1<=quantum<=10):raise ValueError('INVALID_QUANTUM')
    if policy=='FCFS' and quantum is not None:raise ValueError('FCFS_HAS_NO_QUANTUM')
    if not isinstance(jobs,list) or not 1<=len(jobs)<=10:raise ValueError('INVALID_JOB_COUNT')
    for j in jobs:
        if set(j)!={'job','arrival','burst'} or not isinstance(j['job'],str) or not j['job'] or type(j['arrival']) is not int or not 0<=j['arrival']<=100 or type(j['burst']) is not int or not 1<=j['burst']<=20:raise ValueError('INVALID_JOB')
    if len({j['job'] for j in jobs})!=len(jobs):raise ValueError('DUPLICATE_JOB')
    pending=sorted(enumerate(jobs),key=lambda x:(x[1]['arrival'],x[0]));remaining={j['job']:j['burst'] for j in jobs};ready=[];time=0;index=0;first={};finish={};timeline=[]
    def admit():
        nonlocal index
        while index<len(pending) and pending[index][1]['arrival']<=time:
            ready.append(pending[index][1]['job']);index+=1
    while len(finish)<len(jobs):
        admit()
        if not ready:
            next_time=pending[index][1]['arrival'];timeline.append({'job':None,'start':time,'end':next_time});time=next_time;admit()
        job=ready.pop(0);first.setdefault(job,time);duration=remaining[job] if policy=='FCFS' else min(quantum,remaining[job]);timeline.append({'job':job,'start':time,'end':time+duration});time+=duration;remaining[job]-=duration
        # Explicit teaching contract: arrivals through slice-end precede requeue.
        admit()
        if remaining[job]:ready.append(job)
        else:finish[job]=time
    metrics=[]
    for j in jobs:
        name=j['job'];turn=finish[name]-j['arrival'];metrics.append({**j,'firstStart':first[name],'completion':finish[name],'turnaround':turn,'waiting':turn-j['burst'],'response':first[name]-j['arrival']})
    means={k:str(Fraction(sum(m[k] for m in metrics),len(metrics))) for k in ['turnaround','waiting','response']}
    return {'timeline':timeline,'metrics':metrics,'means':means,'horizon':time,'busyTime':sum(j['burst'] for j in jobs),'idleTime':time-sum(j['burst'] for j in jobs)}
