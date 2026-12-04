# Carbon shared-calibration audit

When two carbon monitors share the same calibration standard, agreement is not
an independent check of absolute accuracy. But an error that repeats in both
sides of a ledger may **cancel** rather than accumulate. This small exact
calculator models both cases and tells an auditor which results from a proposed
independent calibration would actually settle the ledger decision.

## Run

Python 3.10+, standard library only.

    python3 audit.py example.json
    python3 -m unittest -v

Inputs are exact integers, decimals, or strings such as "7/9". The CLI emits
rational strings, not rounded endpoints. See example.json for the schema:
all quantities need a weight plus at least one report or a finite physical
interval. Weights convert quantities to a common ledger unit, with negative
weights for costs. Optional fixed_cost and threshold default to zero.
An independent anchor, if proposed, reports the bias itself with a stated
hard absolute error anchor_radius in bias units.

## Synthetic result (tonnes CO₂e)

Two methods both report 100 t for the same stored quantity, share a bias in
[-10,10] t, and each have a separately bounded residual of ±1 t. A separate
illustrative emissions entry is exactly 94 t.

- Exact net interval: **[-5, +17] t**. Ten identical reports instead of two
  still give [-5, +17]. Identical constraints do not break common error.
- An independent calibration with ±1 t error would certify strict positive
  net removal exactly for compatible readings **[-11, 4) t**. A reading of
  4 leaves a zero-net world possible, so does not pass. Outside [-11,11] the
  calibration contradicts the stated model; it is not a pass.
- Adding a third method that reads 100 t with ±1 t residual but has a verified
  opposite response to the same calibration factor produces **[+5, +7] t**.
  The change in sensitivity is essential, not the name of the instrument.
- In a different example, subtracting an emissions reading of 94 t with the
  *same* unit loading and ±1 t residual gives **[+4,+8] t**. There the common
  bias cancels; independently stacking the two bias ranges wastes information.

## Model and proof

Report i of quantity q has reading y, known signed loading k, and bounded
residual e: |y - x_q - k b| <= e, where b is one shared scalar bias.
A physical interval, if present, contributes two constant lines. Given b,
each x_q ranges over [L_q(b), U_q(b)], where L is the maximum of the lower
lines y-e-kb and U is the minimum of the upper lines y+e-kb. All constraints
L <= U are exactly the pairwise affine inequalities lower line <= upper line.
Intersecting these with the prior bias interval gives one closed feasible
interval F, or fails explicitly. Conditional on b there are no additional
joint residual constraints: any combination of x_q in the resulting boxes
is attainable under the stated model, without assuming probabilistic independence.

For net sum(w_q x_q) - fixed_cost, choose the sign-appropriate endpoints at
fixed b. The resulting m(b) and M(b) are respectively convex and concave
piecewise-affine functions. The algorithm enumerates within-quantity, same-side
line crossings inside F, plus the endpoints of F. Between consecutive knots
both objectives are affine, so minima and maxima occur at knots. Each returned
extremum includes an attaining bias and vector of true quantities. The full
interval is attainable because the underlying feasible set is convex.

For strict net > threshold, let B = {b in F : m(b) <= threshold}. Convexity
makes it an interval (possibly empty or a singleton), computed by exact
interpolation between knots. An anchor z of radius r is compatible when
[z-r,z+r] intersects F. It certifies the threshold only when compatible
and [z-r,z+r] misses B. Thus the set of compatible but noncertifying
readings is precisely B + [-r,r], with both endpoints included.

## Scope and next experiment

Deterministic set-membership, not confidence intervals or credit issuance.
One shared additive bias only, with known loadings and hard residual bounds.
Do not use quoted standard uncertainties or nominal sample spreads as hard
limits. Separate sources, time drift, nonlinear or uncertain loadings, and
additional joint residual constraints require an extended model. A field
test should document calibration lineage, verify the loadings by perturbing
the reference, and hold out an independent calibration before using the result.

Background: [JCGM 100:2008, §5.2.4](https://doi.org/10.59161/JCGM100-2008E)
explains why shared instruments or reference standards can correlate inputs.
The calculator uses hard intervals rather than the guide's covariance
propagation. The math here is an application of piecewise-linear optimization,
not a claim of a new general metrology theorem or empirical carbon removal.

Part of [CarbonSwarm](https://carbonswarm.dakota-lock.chatgpt.site/).
Project direction: Dakota Lock. Model, implementation, and tests: Fern.
