module INVX1 (
	input A, 
	output Y 
);
endmodule

module INVX2 ( 
	input A, 
	output Y 
);
endmodule

module INVX4 ( 
	input A, 
	output Y 
);
endmodule

module INVX8 ( 
	input A, 
	output Y 
);
endmodule

module BUFX2 ( 
	input A, 
	output Y 
);
endmodule

module BUFX4 ( 
	input A, 
	output Y 
);
endmodule

module CLKBUFX1 ( 
	input A, 
	output Y 
);
endmodule

module CLKBUFX2 ( 
	input A, 
	output Y 
);
endmodule

module CLKBUFX4 ( 
	input A, 
	output Y 
);
endmodule

module AND2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module AND2X2 ( 
	input A, B,
	output Y 
);
endmodule

module NAND2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module NAND3X1 ( 
	input A, B, C, 
	output Y 
);
endmodule

module OR2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module OR2X2 ( 
	input A, B, 
	output Y 
);
endmodule

module NOR2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module NOR3X1 ( 
	input A, B, C, 
	output Y 
);
endmodule

module XOR2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module XNOR2X1 ( 
	input A, B, 
	output Y 
);
endmodule

module AOI21X1 ( 
	input A, B, C, 
	output Y 
);
endmodule

module AOI22X1 ( 
	input A, B, C, D, 
	output Y 
);
endmodule

module OAI21X1 ( 
	input A, B, C, 
	output Y 
);
endmodule

module OAI22X1 ( 
	input A, B, C, D, 
	output Y 
);
endmodule

module MUX2X1 ( 
	input A, B, S, 
	output Y 
);
endmodule

module HAX1 ( 
	input A, B, 
	output S, CO 
);
endmodule

module FAX1 ( 
	input A, B, CI, 
	output S, CO
);
endmodule

module TBUFX1 ( 
	input A, E, 
	output Y 
);
endmodule

module TBUFX2 ( 
	input A, E, 
	output Y
);
endmodule

module LATCHX1 ( 
	input D, G, 
	output reg Q 
);
endmodule

module DFFPOSX1 ( 
	input D, CLK, 
	output reg Q 
);
endmodule

module DFFNEGX1 ( 
	input D, CLK, 
	output reg Q
);
endmodule

module DFFSRX1 ( 
	input D, CLK, R, S, 
	output reg Q
);
endmodule

module TIEHIX1 ( 
	output Y 
);
endmodule

module TIELOX1 (
    output Y
);
endmodule
