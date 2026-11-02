`timescale 1ns/1ps
// ETRI050 bring-up smoke: synchronous reset, no DFFSR dependency.
module etri050_smoke (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       en,
    input  logic [7:0] d,
    inout  wire  VDD,
    inout  wire  VSS,
    output logic [7:0] q
);
    always_ff @(posedge clk) begin
        if (!rst_n)
            q <= '0;
        else if (en)
            q <= d;
    end
endmodule
