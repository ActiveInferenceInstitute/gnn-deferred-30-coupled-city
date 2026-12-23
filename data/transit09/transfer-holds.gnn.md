# Bus holding with delayed transfer estimates

## GNNSection
ActInfPOMDP

## GNNVersionAndFlags
GNN v1

## ModelName
Bus holding with delayed transfer estimates

## ModelAnnotation
Two routes serve one interchange with three vehicles per route. Scheduled arrivals on each route are ten minutes apart. Inbound arrival jitter and onward travel noise use a travel stream. Boarded passenger dispositions and local approach waves use a separate demand stream. Both streams are paired across policies. The dispatcher observes realized interchange arrival timestamps, the through load, released queue counts, previous departures, and the latest eligible delayed estimate of a connecting arrival and count. Passenger origins and destinations, realized future arrivals, and the full outcomes remain in the evaluator. The passenger and estimate factors refer to the current event or message. Their complete serialized histories appear outside the GNN state summary. Each vehicle can hold for 0, 30 or 60 seconds. Service closes at 3,600 seconds. Queued riders left at closing accrue wait to the horizon and an explicitly separate unresolved-journey term.

Inbound arrival and onward travel jitter use independent integer uniform draws with bounds in the fixture. Onboard load is uniform on the integers from ten to twenty. An onboard rider first draws a route-specific transfer indicator. In the complement the rider alights with probability 0.35 or stays aboard. The fixture supplies the local wave size and each local ready-time offset is drawn uniformly from -180 to 120 seconds. Each feeder estimate adds uniform integer noise to the true readiness time and a clipped integer error from -2 to 2 to the transfer count.

## StateSpaceBlock
arrival[2,3,type=int]
load[2,3,type=int]
queue[2,type=int]
destination[1,type=int]
estimate[1,type=int]
clock[1,type=int]
hold[1,type=int]
departure[2,3,type=int]
wait[1,type=int]
score[1,type=float]

## Connections
arrival>clock
arrival>estimate
destination>queue
load>hold
queue>hold
estimate>hold
clock>hold
hold>departure
arrival>departure
departure>wait
queue>wait
wait>score

## InitialParameterization
routes=2
stops=1
vehicles_per_route=3
capacity=20
headway=600
hold_zero=0
hold_short=30
hold_long=60

## Equations
departure[route,bus] = arrival[route,bus] + hold[route,bus]
boarded_count[route,bus] = min(waiting_at_departure,capacity-through_load)
wait[passenger] = departure_or_horizon[passenger] - ready[passenger]
score = sum(wait) + unresolved_count*unresolved_penalty

## Time
Dynamic
DiscreteTime
ModelTimeHorizon=3600

## Footer
At a common second the implementation processes all vehicle arrivals, alighting, newly ready passengers, current decisions, boarding, and departures in that order. Passenger-level time and completion accounting follow in the evaluator.
