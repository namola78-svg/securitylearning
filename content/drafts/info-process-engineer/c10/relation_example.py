from itertools import product

members = {"M1", "M2"}
courses = {"C1", "C2"}
observations = [("M1", "C1"), ("M1", "C1"), ("M2", "C2")]
relation = set(observations)

def in_domains(pair):
    return len(pair) == 2 and pair[0] in members and pair[1] in courses

results = {
    "observed_rows": len(observations),
    "relation_members": len(relation),
    "cartesian_product_members": len(set(product(members, courses))),
    "repeat_does_not_change_set": relation | {("M1", "C1")} == relation,
    "reorder_does_not_change_set": set(reversed(observations)) == relation,
    "all_members_in_domains": all(in_domains(t) for t in relation),
    "swapped_pair_is_valid": in_domains(("C1", "M1")),
}
for name, value in results.items():
    print(name, value)
