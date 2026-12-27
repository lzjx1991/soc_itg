module uart0_regs (
  input  wire pclk,
  input  wire presetn,
  input  wire [7:0] paddr,
  input  wire psel,
  input  wire penable,
  input  wire pwrite,
  input  wire [31:0] pwdata,
  input  wire [3:0] pstrb,
  output reg  [31:0] prdata,
  output wire pready,
  output reg  pslverr,
  input  wire [2:0] pprot,
  output reg  err_irq,
  output reg  o_ctrl_en,
  output reg  [7:0] o_ctrl_baud,
  input  wire [7:0] i_data_rx,
  output reg  o_int_irq,
  input  wire [3:0] i_int_cnt
);

  assign pready = 1'b1;

  localparam integer OFF_CTRL = 0;
  localparam integer OFF_DATA = 4;
  localparam integer OFF_INT = 8;

  wire wr_ctrl = psel & penable & pwrite & (paddr == OFF_CTRL);
  wire rd_ctrl = psel & penable & ~pwrite & (paddr == OFF_CTRL);
  wire sec_ok_ctrl = 1'b1;
  wire wr_data = psel & penable & pwrite & (paddr == OFF_DATA);
  wire rd_data = psel & penable & ~pwrite & (paddr == OFF_DATA);
  wire sec_ok_data = 1'b1;
  wire wr_int = psel & penable & pwrite & (paddr == OFF_INT);
  wire rd_int = psel & penable & ~pwrite & (paddr == OFF_INT);
  wire sec_ok_int = 1'b1;

  wire [0:0] wmask_ctrl_en = pstrb[0];
  wire [7:0] wmask_ctrl_baud = {pstrb[1], pstrb[1], pstrb[1], pstrb[1], pstrb[1], pstrb[1], pstrb[1], pstrb[1]};
  wire [0:0] wmask_int_irq = pstrb[0];

  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      o_ctrl_en <= 1'd0;
      o_ctrl_baud <= 8'd0;
      o_int_irq <= 1'd0;
    end else begin
      if (wr_ctrl & sec_ok_ctrl) begin
        o_ctrl_en <= (o_ctrl_en & ~wmask_ctrl_en) | (pwdata[0:0] & wmask_ctrl_en);
        o_ctrl_baud <= (o_ctrl_baud & ~wmask_ctrl_baud) | (pwdata[15:8] & wmask_ctrl_baud);
      end
      if (wr_int & sec_ok_int) begin
        o_int_irq <= (o_int_irq & ~wmask_int_irq) | ((o_int_irq & ~pwdata[0:0]) & wmask_int_irq);
      end
    end
  end

  always @(*) begin
    prdata = {32{1'b0}};
    pslverr = 1'b0;
    case (paddr)
      OFF_CTRL: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_ctrl_en;
          prdata[15:8] = o_ctrl_baud;
        end
      end
      OFF_DATA: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[7:0] = i_data_rx;
        end
      end
      OFF_INT: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_int_irq;
          prdata[7:4] = i_int_cnt;
        end
      end
      default: begin
        prdata = {32{1'b0}};
      end
    endcase
  end

  wire sec_violation = 1'b0;
  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      err_irq <= 1'b0;
    end else begin
      err_irq <= psel & penable & ~pwrite & sec_violation;
    end
  end

endmodule
