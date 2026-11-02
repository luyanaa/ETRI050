// Functional models only. No Liberty/timing view is implied.

module INVX1(input A, output Y); assign Y = ~A; endmodule

module NAND2X1(input A, input B, output Y); assign Y = ~(A & B); endmodule

module NOR2X1(input A, input B, output Y); assign Y = ~(A | B); endmodule

module NAND3X1(input A, input B, input C, output Y); assign Y = ~(A & B & C); endmodule

module INVX2(input A, output Y); assign Y = ~A; endmodule

module INVX4(input A, output Y); assign Y = ~A; endmodule

module INVX8(input A, output Y); assign Y = ~A; endmodule

module AOI21X1(input A, input B, input C, output Y); assign Y = ~((A & B) | C); endmodule

module OAI21X1(input A, input B, input C, output Y); assign Y = ~((A | B) & C); endmodule

module BUFX2(input A, output Y); assign Y = A; endmodule

module BUFX4(input A, output Y); assign Y = A; endmodule

module AND2X1(input A, input B, output Y); assign Y = A & B; endmodule

module OR2X1(input A, input B, output Y); assign Y = A | B; endmodule

module CLKBUFX1(input A, output Y); assign Y = A; endmodule

module CLKBUFX2(input A, output Y); assign Y = A; endmodule

module CLKBUFX4(input A, output Y); assign Y = A; endmodule

module NOR3X1(input A, input B, input C, output Y); assign Y = ~(A | B | C); endmodule

module AND2X2(input A, input B, output Y); assign Y = A & B; endmodule

module OR2X2(input A, input B, output Y); assign Y = A | B; endmodule

module AOI22X1(input A, input B, input C, input D, output Y); assign Y = ~((A & B) | (C & D)); endmodule

module OAI22X1(input A, input B, input C, input D, output Y); assign Y = ~((A | B) & (C | D)); endmodule

module XOR2X1(input A, input B, output Y); assign Y = A ^ B; endmodule

module XNOR2X1(input A, input B, output Y); assign Y = ~(A ^ B); endmodule

module HAX1(input A, input B, output SUM, output CO); assign SUM = A ^ B; assign CO = A & B; endmodule

module FAX1(input A, input B, input C, output SUM, output CO); assign SUM = A ^ B ^ C; assign CO = (A & B) | (C & (A ^ B)); endmodule

module TBUFX1(input A, input EN, output Y); assign Y = EN ? A : 1'bz; endmodule

module TBUFX2(input A, input EN, output Y); assign Y = EN ? A : 1'bz; endmodule

module TGX1(input A, input EN, input ENB, output Y); assign Y = EN ? A : 1'bz; endmodule

module MUX2X1(input S, input A, input B, output Y); assign Y = S ? A : B; endmodule

module TIEHIX1(output Y); assign Y = 1'b1; endmodule

module TIELOX1(output Y); assign Y = 1'b0; endmodule

module FILLX1 (); endmodule

module FILLX2 (); endmodule

module FILLX3 (); endmodule

module FILLX4 (); endmodule

module DFFPOSX1(input D, input CLK, output reg Q); always @(posedge CLK) Q <= D; endmodule

module DFFNEGX1(input D, input CLK, output reg Q); always @(negedge CLK) Q <= D; endmodule

module LATCHX1(input D, input EN, input ENB, output reg Q); always @* begin if (EN && !ENB) Q = D; end endmodule

module LATCHNAND1(input D, input EN, output reg Q); always @* begin if (EN) Q = D; end endmodule

module LATCHSRX1(input D, input EN, input SB, input RB, output reg Q); always @* begin if (!SB) Q = 1'b1; else if (!RB) Q = 1'b0; else if (EN) Q = D; end endmodule

module DFFSRX1(input D, input CLK, input S, input R, output reg Q); wire R_EFF; assign R_EFF = R | ~S; always @(posedge CLK or negedge S or negedge R_EFF) if (!S) Q <= 1'b1; else if (!R_EFF) Q <= 1'b0; else Q <= D; endmodule
